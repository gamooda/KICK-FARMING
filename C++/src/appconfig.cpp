#include "appconfig.h"

#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QRegularExpression>
#include <QSaveFile>
#include <QStandardPaths>

AppConfig::AppConfig()
{
    QString root = qEnvironmentVariable("APPDATA");
    if (root.isEmpty())
        root = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
    directory_ = QDir::cleanPath(root + QStringLiteral("/Twitch Farming C++"));
    filePath_ = QDir(directory_).filePath(QStringLiteral("config.json"));
    data_ = defaults();
}

QJsonObject AppConfig::defaults() const
{
    QJsonObject options{
        {QStringLiteral("claim_drops"), true},
        {QStringLiteral("watch_streak"), true},
        {QStringLiteral("claim_moments"), true},
        {QStringLiteral("follow_raid"), true},
        {QStringLiteral("make_predictions"), true},
        {QStringLiteral("chat"), true}
    };

    QJsonObject appSettings{
        {QStringLiteral("minimize_to_tray"), false},
        {QStringLiteral("auto_start_farm"), false},
        {QStringLiteral("ui_sounds"), true},
        {QStringLiteral("ui_sound_volume"), 15}
    };

    QJsonObject betSettings{
        {QStringLiteral("strategy"), QStringLiteral("SMART")},
        {QStringLiteral("percentage"), 5},
        {QStringLiteral("percentage_gap"), 20},
        {QStringLiteral("max_points"), 50000},
        {QStringLiteral("minimum_points"), 0},
        {QStringLiteral("stealth_mode"), false},
        {QStringLiteral("delay"), 6},
        {QStringLiteral("delay_mode"), QStringLiteral("FROM_END")},
        {QStringLiteral("filter_enabled"), false},
        {QStringLiteral("filter_by"), QStringLiteral("TOTAL_USERS")},
        {QStringLiteral("filter_condition"), QStringLiteral("GT")},
        {QStringLiteral("filter_value"), 200}
    };

    return {
        {QStringLiteral("username"), QString()},
        {QStringLiteral("channels"), QJsonArray()},
        {QStringLiteral("settings"), options},
        {QStringLiteral("app_settings"), appSettings},
        {QStringLiteral("bet_settings"), betSettings},
        {QStringLiteral("custom_presets"), QJsonObject()},
        {QStringLiteral("selected_preset"), QStringLiteral("Оптимальный")},
        {QStringLiteral("tutorial_done"), false},
        {QStringLiteral("ui_config_version"), 2}
    };
}

bool AppConfig::load()
{
    data_ = defaults();
    QFile file(filePath_);
    if (!file.exists())
        return save();
    if (!file.open(QIODevice::ReadOnly))
        return false;

    QJsonParseError parseError;
    const QJsonDocument document = QJsonDocument::fromJson(file.readAll(), &parseError);
    file.close();
    if (parseError.error != QJsonParseError::NoError || !document.isObject())
        return false;

    const QJsonObject stored = document.object();
    for (auto it = stored.begin(); it != stored.end(); ++it)
        data_.insert(it.key(), it.value());

    QStringList normalized;
    const QJsonArray storedChannels = data_.value(QStringLiteral("channels")).toArray();
    for (const QJsonValue &value : storedChannels) {
        const QString channel = normalizeChannel(value.toString());
        if (!channel.isEmpty() && !normalized.contains(channel))
            normalized.append(channel);
    }

    QJsonArray channelsArray;
    for (const QString &channel : normalized)
        channelsArray.append(channel);
    data_.insert(QStringLiteral("channels"), channelsArray);

    const QJsonObject base = defaults();
    for (const QString &key : {QStringLiteral("settings"), QStringLiteral("app_settings"), QStringLiteral("bet_settings")}) {
        QJsonObject merged = base.value(key).toObject();
        const QJsonObject saved = data_.value(key).toObject();
        for (auto it = saved.begin(); it != saved.end(); ++it)
            merged.insert(it.key(), it.value());
        data_.insert(key, merged);
    }

    return true;
}

bool AppConfig::save() const
{
    QDir directory(directory_);
    if (!directory.exists() && !directory.mkpath(QStringLiteral(".")))
        return false;

    QSaveFile file(filePath_);
    if (!file.open(QIODevice::WriteOnly))
        return false;

    const QByteArray payload = QJsonDocument(data_).toJson(QJsonDocument::Indented);
    if (file.write(payload) != payload.size()) {
        file.cancelWriting();
        return false;
    }
    return file.commit();
}

QString AppConfig::directory() const
{
    return directory_;
}

QString AppConfig::username() const
{
    return data_.value(QStringLiteral("username")).toString();
}

void AppConfig::setUsername(const QString &username)
{
    data_.insert(QStringLiteral("username"), username.trimmed().toLower());
    save();
}

QStringList AppConfig::channels() const
{
    QStringList result;
    const QJsonArray array = data_.value(QStringLiteral("channels")).toArray();
    for (const QJsonValue &value : array)
        result.append(value.toString());
    return result;
}

bool AppConfig::addChannel(const QString &value, QString *normalized)
{
    const QString channel = normalizeChannel(value);
    if (normalized)
        *normalized = channel;
    if (channel.isEmpty())
        return false;

    QStringList values = channels();
    if (values.contains(channel))
        return false;

    values.append(channel);
    return setChannels(values);
}

bool AppConfig::removeChannel(const QString &value)
{
    const QString channel = normalizeChannel(value);
    QStringList values = channels();
    if (!values.removeOne(channel))
        return false;
    return setChannels(values);
}

bool AppConfig::setChannels(const QStringList &channels)
{
    QStringList normalized;
    for (const QString &value : channels) {
        const QString channel = normalizeChannel(value);
        if (!channel.isEmpty() && !normalized.contains(channel))
            normalized.append(channel);
    }

    QJsonArray array;
    for (const QString &channel : normalized)
        array.append(channel);
    data_.insert(QStringLiteral("channels"), array);
    return save();
}

QJsonObject AppConfig::options() const
{
    return data_.value(QStringLiteral("settings")).toObject();
}

QJsonObject AppConfig::betSettings() const
{
    return data_.value(QStringLiteral("bet_settings")).toObject();
}

QJsonObject AppConfig::appSettings() const
{
    return data_.value(QStringLiteral("app_settings")).toObject();
}

QJsonObject AppConfig::customPresets() const
{
    return data_.value(QStringLiteral("custom_presets")).toObject();
}

QString AppConfig::selectedPreset() const
{
    return data_.value(QStringLiteral("selected_preset")).toString(QStringLiteral("Оптимальный"));
}

bool AppConfig::setOptions(const QJsonObject &options)
{
    QJsonObject merged = this->options();
    for (auto it = options.begin(); it != options.end(); ++it)
        merged.insert(it.key(), it.value());
    data_.insert(QStringLiteral("settings"), merged);
    return save();
}

bool AppConfig::setAppSettings(const QJsonObject &settings)
{
    QJsonObject merged = appSettings();
    for (auto it = settings.begin(); it != settings.end(); ++it)
        merged.insert(it.key(), it.value());
    data_.insert(QStringLiteral("app_settings"), merged);
    return save();
}

bool AppConfig::setBetSettings(const QJsonObject &settings)
{
    QJsonObject merged = betSettings();
    for (auto it = settings.begin(); it != settings.end(); ++it)
        merged.insert(it.key(), it.value());
    data_.insert(QStringLiteral("bet_settings"), merged);
    return save();
}

bool AppConfig::setCustomPresets(const QJsonObject &presets)
{
    data_.insert(QStringLiteral("custom_presets"), presets);
    return save();
}

bool AppConfig::setSelectedPreset(const QString &name)
{
    data_.insert(QStringLiteral("selected_preset"), name.trimmed());
    return save();
}

QString AppConfig::normalizeChannel(const QString &rawValue)
{
    QString value = rawValue.trimmed();
    const QRegularExpression kickPrefix(QStringLiteral("^(?:kick:|(?:https?://)?(?:www\\.)?kick\\.com/)"), QRegularExpression::CaseInsensitiveOption);
    const QRegularExpression twitchPrefix(QStringLiteral("^(?:https?://)?(?:www\\.)?twitch\\.tv/"), QRegularExpression::CaseInsensitiveOption);
    const bool isKick = kickPrefix.match(value).hasMatch();

    value.remove(kickPrefix);
    value.remove(twitchPrefix);
    value = value.section('/', 0, 0).section('?', 0, 0).section('#', 0, 0);
    value.remove(QRegularExpression(QStringLiteral("^@")));
    value = value.trimmed().toLower();

    if (!QRegularExpression(QStringLiteral("^[a-z0-9_]{1,25}$")).match(value).hasMatch())
        return {};

    return isKick ? QStringLiteral("kick:") + value : value;
}
