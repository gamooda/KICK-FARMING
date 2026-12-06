#include "appcontroller.h"
#include "twitchauth.h"
#include "twitchapiclient.h"
#include "twitchfarmengine.h"
#include "applogger.h"

#include <QJsonArray>
#include <QJsonValue>
#include <QFile>
#include <QRegularExpression>
#include <QDateTime>
#include <QHash>

TwitchApplicationController::TwitchApplicationController(QObject *parent)
    : QObject(parent)
{
    config_.load();
    auth_ = new TwitchAuthManager(this);
    api_ = new TwitchApiClient(this);
    farm_ = new TwitchFarmEngine(this);
    farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));

    pointsRefreshTimer_.setInterval(30000);
    connect(&pointsRefreshTimer_, &QTimer::timeout, this, [this] {
        if (!farm_->isRunning())
            return;
        for (const QJsonValue &slotValue : slots_) {
            const QString login = slotValue.toObject().value(QStringLiteral("login")).toString();
            if (!login.isEmpty() && !login.startsWith(QStringLiteral("kick:")))
                api_->fetchChannelPoints(login);
        }
    });

    QFile recentLogFile(AppLogger::logFilePath());
    if (recentLogFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
        const QStringList lines = QString::fromUtf8(recentLogFile.readAll()).split(QRegularExpression(QStringLiteral("[\\r\\n]+")), Qt::SkipEmptyParts);
        const int first = qMax(0, lines.size() - 500);
        for (int i = first; i < lines.size(); ++i)
            logs_.append(lines.at(i));
    }

    connect(auth_, &TwitchAuthManager::statusChanged, this, [this](const QString &value) {
        status_ = value;
        publish();
    });
    connect(auth_, &TwitchAuthManager::deviceCodeReady, this, [this](const QString &code, const QString &url) {
        status_ = QStringLiteral("Подтверди вход в Twitch");
        deviceCode_ = code;
        verificationUrl_ = url;
        publish();
        emit openExternalUrl(url);
    });
    connect(auth_, &TwitchAuthManager::authenticated, this, [this](const QString &username, const QString &userId) {
        config_.setUsername(username);
        api_->setCredentials(auth_->accessToken(), userId);
        farm_->setCredentials(auth_->accessToken(), userId);
        farm_->setChannels(config_.channels());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        if (config_.appSettings().value(QStringLiteral("auto_start_farm")).toBool(false)) farm_->start();
        if (farm_->isRunning())
            pointsRefreshTimer_.start();
        api_->fetchAccountProfile();
        api_->fetchFollowedChannels();
        api_->fetchDropsInventory();
        for (const QString &channel : config_.channels())
            if (!channel.startsWith(QStringLiteral("kick:"))) api_->fetchChannelPoints(channel);
        sessionClock_.start();
        status_ = QStringLiteral("Подключён Twitch · %1").arg(username);
        publish();
    });
    connect(auth_, &TwitchAuthManager::failed, this, [this](const QString &message) {
        lastError_ = message;
        status_ = message;
        notify(QStringLiteral("Ошибка: ") + message);
        publish();
    });
    connect(api_, &TwitchApiClient::accountProfileReady, this, [this](const QJsonObject &profile) {
        profile_ = profile;
        publish();
    });
    connect(api_, &TwitchApiClient::followedChannelsReady, this, [this](const QJsonArray &channels) {
        followers_ = channels;
        publish();
    });
    connect(api_, &TwitchApiClient::dropsInventoryReady, this, [this](const QJsonArray &drops) {
        const QJsonArray previousDrops = drops_;
        QHash<QString, QJsonObject> previousRewards;
        for (const QJsonValue &campaignValue : previousDrops) {
            const QJsonObject campaign = campaignValue.toObject();
            for (const QJsonValue &rewardValue : campaign.value(QStringLiteral("rewards")).toArray()) {
                const QJsonObject reward = rewardValue.toObject();
                QString identity = reward.value(QStringLiteral("dropInstanceID")).toString();
                if (identity.isEmpty()) identity = reward.value(QStringLiteral("id")).toString();
                if (!identity.isEmpty())
                    previousRewards.insert(campaign.value(QStringLiteral("id")).toString() + QLatin1Char('|') + identity, reward);
            }
        }
        QJsonObject merged;
        for (const QJsonValue &value : drops_) {
            const QJsonObject item = value.toObject();
            merged.insert(item.value(QStringLiteral("id")).toString(), item);
        }
        for (const QJsonValue &value : drops) {
            const QJsonObject item = value.toObject();
            merged.insert(item.value(QStringLiteral("id")).toString(), item);
        }
        QJsonArray combined;
        for (auto it = merged.begin(); it != merged.end(); ++it)
            combined.append(it.value());
        drops_ = combined;
        if (!previousDrops.isEmpty()) {
            for (const QJsonValue &campaignValue : drops_) {
                const QJsonObject campaign = campaignValue.toObject();
                for (const QJsonValue &rewardValue : campaign.value(QStringLiteral("rewards")).toArray()) {
                    const QJsonObject reward = rewardValue.toObject();
                    QString identity = reward.value(QStringLiteral("dropInstanceID")).toString();
                    if (identity.isEmpty()) identity = reward.value(QStringLiteral("id")).toString();
                    const QJsonObject previous = previousRewards.value(campaign.value(QStringLiteral("id")).toString() + QLatin1Char('|') + identity);
                    if (reward.value(QStringLiteral("claimed")).toBool() && !previous.value(QStringLiteral("claimed")).toBool()) {
                        appendExternalLog(QStringLiteral("SUCCESS"), QStringLiteral("Twitch Drop получен: %1 · %2").arg(reward.value(QStringLiteral("name")).toString(QStringLiteral("Награда")), campaign.value(QStringLiteral("name")).toString()));
                    } else if (reward.value(QStringLiteral("claimable")).toBool() && !previous.value(QStringLiteral("claimable")).toBool()) {
                        appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Twitch Drop готов к получению: %1 · %2").arg(reward.value(QStringLiteral("name")).toString(QStringLiteral("Награда")), campaign.value(QStringLiteral("name")).toString()));
                    }
                }
            }
        }
        if (config_.options().value(QStringLiteral("claim_drops")).toBool(true)) {
            for (const QJsonValue &campaignValue : drops_) {
                const QJsonArray rewards = campaignValue.toObject().value(QStringLiteral("rewards")).toArray();
                for (const QJsonValue &rewardValue : rewards) {
                    const QJsonObject reward = rewardValue.toObject();
                    const QString instanceId = reward.value(QStringLiteral("dropInstanceID")).toString();
                    if (reward.value(QStringLiteral("claimable")).toBool() && !instanceId.isEmpty() && !dropClaimsInFlight_.contains(instanceId)) {
                        dropClaimsInFlight_.insert(instanceId);
                        api_->claimDrop(instanceId);
                    }
                }
            }
        }
        publish();
    });
    connect(api_, &TwitchApiClient::dropClaimResult, this, [this](const QString &, bool success) {
        if (success) api_->fetchDropsInventory();
        publish();
    });
    connect(api_, &TwitchApiClient::channelPointsReady, this, [this](const QString &login, int balance, const QString &pointsName, const QString &iconUrl) {
        const QJsonObject previous = points_.value(login).toObject();
        const int previousBalance = previous.value(QStringLiteral("balance")).toInt(-1);
        if (previousBalance >= 0 && balance != previousBalance) {
            const int delta = balance - previousBalance;
            if (delta > 0) {
                QJsonArray next;
                next.append(QJsonObject{
                {QStringLiteral("login"), login},
                {QStringLiteral("amount"), balance - previousBalance},
                {QStringLiteral("balance"), balance},
                {QStringLiteral("name"), pointsName},
                {QStringLiteral("time"), QDateTime::currentDateTime().toString(QStringLiteral("HH:mm"))}
            });
            for (const QJsonValue &value : recentRewards_) {
                if (next.size() >= 6)
                    break;
                next.append(value);
            }
                recentRewards_ = next;
            }
            appendExternalLog(delta > 0 ? QStringLiteral("SUCCESS") : QStringLiteral("INFO"),
                QStringLiteral("%1 %2 %3 для @%4.")
                    .arg(delta > 0 ? QStringLiteral("Начислено") : QStringLiteral("Потрачено"))
                    .arg(qAbs(delta))
                    .arg(pointsName.isEmpty() ? QStringLiteral("баллов") : pointsName, login));
        }
        points_.insert(login, QJsonObject{{QStringLiteral("balance"), balance}, {QStringLiteral("name"), pointsName}, {QStringLiteral("icon"), iconUrl}});
        farm_->setChannelPoints(login, balance);
        publish();
    });
    connect(api_, &TwitchApiClient::activityLog, this, [this](const QString &level, const QString &message) {
        appendExternalLog(level, message);
    });
    connect(api_, &TwitchApiClient::errorOccurred, this, [this](const QString &message) {
        lastError_ = message;
        appendExternalLog(QStringLiteral("ERROR"), message);
        notify(QStringLiteral("Ошибка: ") + message);
        publish();
    });
    connect(farm_, &TwitchFarmEngine::channelPointsChanged, this, [this](const QString &login, int balance) {
        QJsonObject point = points_.value(login).toObject();
        point.insert(QStringLiteral("balance"), balance);
        points_.insert(login, point);
        publish();
    });
    connect(farm_, &TwitchFarmEngine::statusChanged, this, [this](const QString &value) {
        farmStatus_ = value;
        publish();
    });
    connect(farm_, &TwitchFarmEngine::activeSlotsChanged, this, [this](const QJsonArray &value) {
        slots_ = value;
        publish();
    });
    connect(farm_, &TwitchFarmEngine::logMessage, this, [this](const QString &message) {
        appendRecentLog(message);
    });

    if (auth_->restoreSession())
        status_ = QStringLiteral("Восстанавливаю сессию Twitch");
    else
        status_ = QStringLiteral("Требуется подключение Twitch");
    publish();
}

QJsonObject TwitchApplicationController::state() const
{
    QJsonArray channels;
    for (const QString &channel : config_.channels())
        channels.append(channel);

    return {
        {QStringLiteral("type"), QStringLiteral("state")},
        {QStringLiteral("authenticated"), auth_->isAuthenticated()},
        {QStringLiteral("username"), auth_->username()},
        {QStringLiteral("status"), status_},
        {QStringLiteral("farmStatus"), farmStatus_},
        {QStringLiteral("farmRunning"), farm_->isRunning()},
        {QStringLiteral("channels"), channels},
        {QStringLiteral("followers"), followers_},
        {QStringLiteral("drops"), drops_},
        {QStringLiteral("profile"), profile_},
        {QStringLiteral("options"), config_.options()},
        {QStringLiteral("appSettings"), config_.appSettings()},
        {QStringLiteral("betSettings"), config_.betSettings()},
        {QStringLiteral("customPresets"), config_.customPresets()},
        {QStringLiteral("selectedPreset"), config_.selectedPreset()},
        {QStringLiteral("points"), points_},
        {QStringLiteral("sessionSeconds"), auth_->isAuthenticated() && sessionClock_.isValid() ? sessionClock_.elapsed() / 1000 : 0},
        {QStringLiteral("version"), QStringLiteral(APP_VERSION)},
        {QStringLiteral("dataDirectory"), config_.directory()},
        {QStringLiteral("slots"), slots_},
        {QStringLiteral("onlineChannels"), QJsonArray::fromStringList(farm_->onlineChannels())},
        {QStringLiteral("recentRewards"), recentRewards_},
        {QStringLiteral("logs"), logs_},
        {QStringLiteral("error"), lastError_},
        {QStringLiteral("deviceCode"), deviceCode_},
        {QStringLiteral("verificationUrl"), verificationUrl_}
    };
}

void TwitchApplicationController::publish()
{
    emit stateChanged(state());
}

void TwitchApplicationController::notify(const QString &message)
{
    const QString value = message.trimmed();
    if (!value.isEmpty())
        emit notificationRaised(value);
}

void TwitchApplicationController::appendRecentLog(const QString &message)
{
    const QString normalized = message.toLower();
    const bool isError = normalized.contains(QStringLiteral("error"))
        || normalized.contains(QStringLiteral("failed"))
        || normalized.contains(QStringLiteral("ошиб"))
        || normalized.contains(QStringLiteral("не удалось"))
        || normalized.contains(QStringLiteral("rejected"));
    const bool isWarning = normalized.contains(QStringLiteral("warning"))
        || normalized.contains(QStringLiteral("ожидаю"))
        || normalized.contains(QStringLiteral("waiting"));
    appendExternalLog(isError ? QStringLiteral("ERROR") : (isWarning ? QStringLiteral("WARNING") : QStringLiteral("INFO")), message);
}

void TwitchApplicationController::appendExternalLog(const QString &level, const QString &message)
{
    const QString value = message.trimmed();
    if (value.isEmpty())
        return;
    const QString normalizedLevel = level.trimmed().isEmpty() ? QStringLiteral("INFO") : level.trimmed().toUpper();
    AppLogger::write(normalizedLevel, value);
    logs_.append(QDateTime::currentDateTime().toString(QStringLiteral("yyyy-MM-dd HH:mm:ss.zzz [")) + normalizedLevel + QStringLiteral("] ") + value);
    while (logs_.size() > 500)
        logs_.removeFirst();
    publish();
}

void TwitchApplicationController::startLogin()
{
    lastError_.clear();
    deviceCode_.clear();
    verificationUrl_.clear();
    auth_->startLogin();
}

void TwitchApplicationController::toggleFarm()
{
    if (!auth_->isAuthenticated()) {
        lastError_ = QStringLiteral("Сначала подключи Twitch.");
        notify(QStringLiteral("Ошибка: ") + lastError_);
        publish();
        return;
    }
    if (farm_->isRunning()) {
        pointsRefreshTimer_.stop();
        appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Пользователь запросил остановку фарма."));
        farm_->stop();
        notify(QStringLiteral("Остановка фарма запрошена."));
    } else {
        appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Запуск сессии фарма. Каналы в порядке приоритета: %1.")
            .arg(config_.channels().join(QStringLiteral(" → "))));
        farm_->setChannels(config_.channels());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        farm_->start();
        if (farm_->isRunning())
            pointsRefreshTimer_.start();
        notify(QStringLiteral("Запуск фарма запрошен."));
    }
}

void TwitchApplicationController::addChannel(const QString &channel)
{
    QString normalized;
    if (!config_.addChannel(channel, &normalized)) {
        lastError_ = QStringLiteral("Не удалось добавить канал.");
        notify(lastError_);
        publish();
        return;
    }
    farm_->setChannels(config_.channels());
    if (auth_->isAuthenticated() && !normalized.startsWith(QStringLiteral("kick:")))
        api_->fetchChannelPoints(normalized);
    lastError_.clear();
    notify(QStringLiteral("Канал добавлен."));
    publish();
}

void TwitchApplicationController::removeChannel(const QString &channel)
{
    config_.removeChannel(channel);
    farm_->setChannels(config_.channels());
    notify(QStringLiteral("Канал удалён."));
    publish();
}

void TwitchApplicationController::refreshFollowers()
{
    if (auth_->isAuthenticated()) {
        api_->fetchFollowedChannels();
        notify(QStringLiteral("Загрузка списка подписок запущена."));
    }
}

void TwitchApplicationController::handleMessage(const QJsonObject &message)
{
    const QString action = message.value(QStringLiteral("action")).toString();
    if (action == QStringLiteral("login")) {
        const QString preferredUsername = message.value(QStringLiteral("preferredUsername")).toString().trimmed();
        if (!preferredUsername.isEmpty())
            config_.setUsername(preferredUsername);
        startLogin();
        notify(QStringLiteral("Запрос авторизации Twitch отправлен."));
    } else if (action == QStringLiteral("logout")) {
        pointsRefreshTimer_.stop();
        farm_->stop();
        auth_->logout();
        config_.setUsername(QString());
        status_ = QStringLiteral("Требуется подключение Twitch");
        profile_ = {};
        followers_ = {};
        drops_ = {};
        points_ = {};
        deviceCode_.clear();
        verificationUrl_.clear();
        notify(QStringLiteral("Сессия Twitch завершена."));
        publish();
    } else if (action == QStringLiteral("toggleFarm")) {
        toggleFarm();
    } else if (action == QStringLiteral("addChannel")) {
        addChannel(message.value(QStringLiteral("channel")).toString());
    } else if (action == QStringLiteral("removeChannel")) {
        removeChannel(message.value(QStringLiteral("channel")).toString());
    } else if (action == QStringLiteral("reorderChannels")) {
        const QStringList current = config_.channels();
        QStringList ordered;
        for (const QJsonValue &value : message.value(QStringLiteral("channels")).toArray()) {
            const QString login = value.toString().trimmed().toLower();
            if (current.contains(login) && !ordered.contains(login))
                ordered.append(login);
        }
        for (const QString &login : current)
            if (!ordered.contains(login))
                ordered.append(login);
        if (config_.setChannels(ordered)) {
            farm_->setChannels(ordered);
            appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Изменён приоритет каналов: %1").arg(ordered.join(QStringLiteral(" → "))));
            notify(QStringLiteral("Приоритет каналов обновлён."));
        } else {
            notify(QStringLiteral("Не удалось сохранить порядок каналов."));
        }
        publish();
    } else if (action == QStringLiteral("refreshFollowers")) {
        refreshFollowers();
    } else if (action == QStringLiteral("refreshDrops")) {
        if (auth_->isAuthenticated()) {
            appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Запрошено обновление инвентаря Twitch Drops."));
            drops_ = {};
            api_->fetchDropsInventory();
            notify(QStringLiteral("Обновление кампаний Twitch и Kick запущено."));
            publish();
        }
    } else if (action == QStringLiteral("claimDrop")) {
        if (auth_->isAuthenticated()) {
            appendExternalLog(QStringLiteral("INFO"), QStringLiteral("Пользователь запросил получение Twitch Drop."));
            api_->claimDrop(message.value(QStringLiteral("dropInstanceID")).toString());
        }
    } else if (action == QStringLiteral("openUrl")) {
        emit openExternalUrl(message.value(QStringLiteral("url")).toString());
    } else if (action == QStringLiteral("setOptions")) {
        config_.setOptions(message.value(QStringLiteral("value")).toObject());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        publish();
    } else if (action == QStringLiteral("setAppSettings")) {
        config_.setAppSettings(message.value(QStringLiteral("value")).toObject());
    } else if (action == QStringLiteral("saveSettings")) {
        const bool optionsSaved = config_.setOptions(message.value(QStringLiteral("options")).toObject());
        const bool appSettingsSaved = config_.setAppSettings(message.value(QStringLiteral("appSettings")).toObject());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        notify(optionsSaved && appSettingsSaved ? QStringLiteral("Настройки сохранены.") : QStringLiteral("Не удалось сохранить настройки."));
        publish();
    } else if (action == QStringLiteral("setBetSettings")) {
        config_.setBetSettings(message.value(QStringLiteral("value")).toObject());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        publish();
    } else if (action == QStringLiteral("saveBetSettings")) {
        const bool saved = config_.setBetSettings(message.value(QStringLiteral("value")).toObject());
        farm_->setPredictionSettings(config_.betSettings(), config_.options().value(QStringLiteral("make_predictions")).toBool(true));
        notify(saved ? QStringLiteral("Параметры прогнозов сохранены.") : QStringLiteral("Не удалось сохранить параметры."));
        publish();
    } else if (action == QStringLiteral("setCustomPresets")) {
        const bool saved = config_.setCustomPresets(message.value(QStringLiteral("value")).toObject());
        if (!message.value(QStringLiteral("notification")).toString().isEmpty())
            notify(saved ? message.value(QStringLiteral("notification")).toString() : QStringLiteral("Не удалось сохранить пресет."));
        publish();
    } else if (action == QStringLiteral("setSelectedPreset")) {
        config_.setSelectedPreset(message.value(QStringLiteral("value")).toString());
        publish();
    } else if (action == QStringLiteral("clearLogs")) {
        QFile file(AppLogger::logFilePath());
        const bool cleared = file.open(QIODevice::WriteOnly | QIODevice::Truncate);
        if (cleared) {
            file.close();
            logs_ = {};
            notify(QStringLiteral("Журнал очищен."));
        } else {
            notify(QStringLiteral("Не удалось очистить журнал."));
        }
        publish();
    } else if (action == QStringLiteral("getLogs")) {
        QFile file(AppLogger::logFilePath());
        QJsonArray logs;
        if (file.open(QIODevice::ReadOnly | QIODevice::Text)) {
            const QStringList lines = QString::fromUtf8(file.readAll()).split(QRegularExpression(QStringLiteral("[\\r\\n]+")), Qt::SkipEmptyParts);
            const int first = qMax(0, lines.size() - 500);
            for (int i = first; i < lines.size(); ++i) logs.append(lines.at(i));
        }
        logs_ = logs;
        publish();
    } else if (action == QStringLiteral("getState")) {
        publish();
    }
}