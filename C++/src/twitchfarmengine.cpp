#include "twitchfarmengine.h"

#include <QDateTime>
#include <QSslError>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QNetworkRequest>
#include <QRegularExpression>
#include <QRandomGenerator>
#include <QJsonArray>
#include "predictionbet.h"
#include <QUrl>
#include <QUrlQuery>
#include <QUuid>

namespace {
const QString clientId = QStringLiteral("ue6666qo983tsx6so1t0vnawi233wa");
const QString clientVersion = QStringLiteral("ef928475-9403-42f2-8a34-55784bd08e16");
const QString userAgent = QStringLiteral("Mozilla/5.0 (Linux; Android 7.1; Smart Box C1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36");
const QString spadeUserAgent = QStringLiteral("Mozilla/5.0 (X11; Linux x86_64; rv:85.0) Gecko/20100101 Firefox/85.0");
}

TwitchFarmEngine::TwitchFarmEngine(QObject *parent)
    : QObject(parent)
{
    deviceId_ = QUuid::createUuid().toString(QUuid::Id128);
    clientSessionId_ = QUuid::createUuid().toString(QUuid::Id128);

    pollTimer_.setInterval(15000);
    minuteTimer_.setInterval(60000);
    rotationTimer_.setInterval(330000);
    predictionTimer_.setInterval(5000);

    connect(&pollTimer_, &QTimer::timeout, this, [this] {
        refreshStreams();
        watchActiveSlots();
    });
    connect(&minuteTimer_, &QTimer::timeout, this, &TwitchFarmEngine::sendMinuteWatched);
    connect(&predictionTimer_, &QTimer::timeout, this, &TwitchFarmEngine::pollPredictions);
    connect(&rotationTimer_, &QTimer::timeout, this, [this] {
        chooseSlots(true);
        watchActiveSlots();
    });

    eventSubReconnectTimer_.setSingleShot(true);
    eventSubReconnectTimer_.setInterval(5000);
    connect(&eventSubReconnectTimer_, &QTimer::timeout, this, &TwitchFarmEngine::connectEventSub);
    connect(&eventSubSocket_, &QWebSocket::connected, this, [this] {
        emit logMessage(QStringLiteral("Twitch EventSub WebSocket подключён."));
    });
    connect(&eventSubSocket_, &QWebSocket::errorOccurred, this, [this](QAbstractSocket::SocketError error) {
        emit logMessage(QStringLiteral("Ошибка EventSub WebSocket · код %1 · %2")
            .arg(static_cast<int>(error)).arg(eventSubSocket_.errorString()));
    });
    connect(&eventSubSocket_, &QWebSocket::sslErrors, this, [this](const QList<QSslError> &errors) {
        for (const QSslError &error : errors)
            emit logMessage(QStringLiteral("EventSub SSL error %1 · %2")
                .arg(static_cast<int>(error.error())).arg(error.errorString()));
    });
    connect(&eventSubSocket_, &QWebSocket::textMessageReceived, this, &TwitchFarmEngine::handleEventSubMessage);
    connect(&eventSubSocket_, &QWebSocket::disconnected, this, [this] {
        if (!running_)
            return;
        if (!eventSubReconnectUrl_.isEmpty()) {
            const QUrl reconnectUrl(eventSubReconnectUrl_);
            eventSubReconnectUrl_.clear();
            emit logMessage(QStringLiteral("EventSub: выполняю передачу сессии на reconnect URL."));
            QTimer::singleShot(200, this, [this, reconnectUrl] {
                if (running_)
                    eventSubSocket_.open(reconnectUrl);
            });
            return;
        }
        eventSubSessionId_.clear();
        eventSubSubscribedChannels_.clear();
        eventSubSessionTransferPending_ = false;
        emit logMessage(QStringLiteral("EventSub WebSocket отключён · %1 · повторное подключение через 5 секунд.")
            .arg(eventSubSocket_.errorString().isEmpty() ? QStringLiteral("соединение закрыто") : eventSubSocket_.errorString()));
        if (!eventSubReconnectTimer_.isActive())
            eventSubReconnectTimer_.start();
    });
}

void TwitchFarmEngine::setCredentials(const QString &accessToken, const QString &userId)
{
    accessToken_ = accessToken;
    userId_ = userId;
}

void TwitchFarmEngine::setPredictionSettings(const QJsonObject &settings, bool enabled)
{
    predictionSettings_ = settings;
    predictionsEnabled_ = enabled;
    if (!predictionsEnabled_) {
        predictionTimer_.stop();
        cancelPendingPredictions();
    } else if (running_) {
        if (!predictionTimer_.isActive())
            predictionTimer_.start();
        pollPredictions();
    }
}

void TwitchFarmEngine::setChannelPoints(const QString &login, int balance)
{
    const QString normalized = login.trimmed().toLower();
    if (!normalized.isEmpty())
        channelPoints_.insert(normalized, qMax(0, balance));
}

void TwitchFarmEngine::setChannels(const QStringList &channels)
{
    configuredChannels_.clear();
    for (const QString &raw : channels) {
        const QString login = raw.trimmed().toLower();
        if (!login.isEmpty() && !login.startsWith(QStringLiteral("kick:")) && !configuredChannels_.contains(login))
            configuredChannels_.append(login);
    }
    if (running_) {
        QStringList prioritized;
        for (const QString &login : configuredChannels_)
            if (onlineChannels_.contains(login))
                prioritized.append(login);
        onlineChannels_ = prioritized;
        chooseSlots(false);
    }
}

void TwitchFarmEngine::start()
{
    if (running_)
        return;
    if (accessToken_.isEmpty() || userId_.isEmpty()) {
        emit statusChanged(QStringLiteral("Сначала подключи Twitch."));
        return;
    }
    if (configuredChannels_.isEmpty()) {
        emit statusChanged(QStringLiteral("Добавь Twitch-каналы для фарминга."));
        return;
    }

    running_ = true;
    rotationCursor_ = 0;
    emit statusChanged(QStringLiteral("Запуск Twitch-фарма…"));
    emit logMessage(QStringLiteral("Сессия фарма запущена. Каналы в порядке приоритета: %1.")
        .arg(configuredChannels_.join(QStringLiteral(" → "))));
    pollTimer_.start();
    minuteTimer_.start();
    rotationTimer_.start();
    if (predictionsEnabled_) {
        predictionTimer_.start();
        pollPredictions();
    }
    connectEventSub();
    refreshStreams();
}

void TwitchFarmEngine::stop()
{
    if (!running_)
        return;
    running_ = false;
    pollTimer_.stop();
    minuteTimer_.stop();
    rotationTimer_.stop();
    predictionTimer_.stop();
    eventSubReconnectTimer_.stop();
    eventSubReconnectUrl_.clear();
    eventSubSessionId_.clear();
    eventSubSubscribedChannels_.clear();
    handledRaidIds_.clear();
    eventSubSessionTransferPending_ = false;
    eventSubSocket_.close();
    cancelPendingPredictions();
    activeSlots_.clear();
    onlineChannels_.clear();
    publishSlots();
    emit statusChanged(QStringLiteral("Twitch-фарм остановлен."));
    emit logMessage(QStringLiteral("Сессия фарма остановлена."));
}

bool TwitchFarmEngine::isRunning() const
{
    return running_;
}

QStringList TwitchFarmEngine::onlineChannels() const
{
    return running_ ? onlineChannels_ : QStringList();
}

QNetworkRequest TwitchFarmEngine::makeHelixRequest(const QUrl &url) const
{
    QNetworkRequest request(url);
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("Authorization", QByteArray("Bearer ") + accessToken_.toUtf8());
    request.setRawHeader("User-Agent", "Twitch-Farming-Cpp/0.1");
    request.setRawHeader("Accept", "application/json");
    return request;
}

void TwitchFarmEngine::refreshStreams()
{
    if (!running_ || streamsLoading_ || configuredChannels_.isEmpty())
        return;

    QUrl url(QStringLiteral("https://api.twitch.tv/helix/streams"));
    QUrlQuery query;
    for (const QString &login : configuredChannels_)
        query.addQueryItem(QStringLiteral("user_login"), login);
    url.setQuery(query);

    streamsLoading_ = true;
    QNetworkReply *reply = network_.get(makeHelixRequest(url));
    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        streamsLoading_ = false;
        const QByteArray body = reply->readAll();
        const QJsonDocument document = QJsonDocument::fromJson(body);
        if (reply->error() != QNetworkReply::NoError || !document.isObject()) {
            emit logMessage(QStringLiteral("Helix streams error: %1").arg(reply->errorString()));
            reply->deleteLater();
            return;
        }

        const QStringList previousOnline = onlineChannels_;
        QStringList online;
        const QJsonArray data = document.object().value(QStringLiteral("data")).toArray();
        for (const QJsonValue &value : data) {
            const QJsonObject row = value.toObject();
            const QString login = row.value(QStringLiteral("user_login")).toString().toLower();
            if (login.isEmpty())
                continue;

            TwitchFarmStream stream = streams_.value(login);
            const QString broadcastId = row.value(QStringLiteral("id")).toString();
            if (!stream.broadcastId.isEmpty() && stream.broadcastId != broadcastId) {
                stream.hlsUrl.clear();
                stream.spadeUrl.clear();
                stream.watchedSegments.clear();
                stream.watchedSegmentOrder.clear();
                stream.lastMinuteSent = 0;
                stream.lastSegmentAt = 0;
            }

            stream.login = login;
            stream.userId = row.value(QStringLiteral("user_id")).toString();
            stream.broadcastId = broadcastId;
            stream.gameId = row.value(QStringLiteral("game_id")).toString();
            stream.gameName = row.value(QStringLiteral("game_name")).toString();
            stream.title = row.value(QStringLiteral("title")).toString();
            stream.viewerCount = row.value(QStringLiteral("viewer_count")).toInt();
            streams_.insert(login, stream);
            online.append(login);
        }

        QStringList prioritizedOnline;
        for (const QString &configured : configuredChannels_)
            if (online.contains(configured))
                prioritizedOnline.append(configured);
        onlineChannels_ = prioritizedOnline;
        subscribeRaidEvents();
        for (const QString &login : onlineChannels_) {
            if (!previousOnline.contains(login)) {
                const TwitchFarmStream stream = streams_.value(login);
                emit logMessage(QStringLiteral("Канал @%1 вышел в эфир · %2 · %3 зрителей.")
                    .arg(login, stream.gameName.isEmpty() ? QStringLiteral("Категория не указана") : stream.gameName)
                    .arg(stream.viewerCount));
            }
        }
        for (const QString &login : previousOnline) {
            if (!onlineChannels_.contains(login))
                emit logMessage(QStringLiteral("Канал @%1 больше не в эфире.").arg(login));
        }
        chooseSlots(false);
        reply->deleteLater();
    });
}

void TwitchFarmEngine::chooseSlots(bool rotate)
{
    if (!running_)
        return;

    const QStringList previousSlots = activeSlots_;
    QStringList available;
    for (const QString &login : onlineChannels_) {
        if (streams_.contains(login))
            available.append(login);
    }

    if (available.isEmpty()) {
        const bool hadSlots = !activeSlots_.isEmpty();
        activeSlots_.clear();
        if (hadSlots)
            emit logMessage(QStringLiteral("Все каналы офлайн. Ожидаю следующий эфир."));
        publishSlots();
        emit statusChanged(QStringLiteral("Ожидаю онлайн-каналы Twitch…"));
        return;
    }

    if (rotate) {
        activeSlots_.clear();
        rotationCursor_ = rotationCursor_ % available.size();
        for (int index = 0; index < qMin(2, static_cast<int>(available.size())); ++index)
            activeSlots_.append(available.at((rotationCursor_ + index) % available.size()));
        rotationCursor_ = (rotationCursor_ + 2) % available.size();
    } else {
        for (auto it = activeSlots_.begin(); it != activeSlots_.end();) {
            if (!available.contains(*it))
                it = activeSlots_.erase(it);
            else
                ++it;
        }
        for (const QString &login : available) {
            if (activeSlots_.size() >= 2)
                break;
            if (!activeSlots_.contains(login))
                activeSlots_.append(login);
        }
        if (rotationCursor_ == 0 && !available.isEmpty())
            rotationCursor_ = activeSlots_.size() % available.size();
    }

    if (previousSlots != activeSlots_) {
        const QString slotOne = activeSlots_.value(0);
        const QString slotTwo = activeSlots_.value(1);
        emit logMessage(QStringLiteral("%1. Слот 1: %2 · Слот 2: %3.")
            .arg(rotate ? QStringLiteral("Ротация активных каналов") : QStringLiteral("Выбор каналов по приоритету"))
            .arg(slotOne.isEmpty() ? QStringLiteral("ожидание") : QStringLiteral("@") + slotOne,
                 slotTwo.isEmpty() ? QStringLiteral("ожидание") : QStringLiteral("@") + slotTwo));
    }
    publishSlots();
    watchActiveSlots();
    if (predictionsEnabled_)
        pollPredictions();
}

void TwitchFarmEngine::publishSlots()
{
    QJsonArray result;
    for (const QString &login : activeSlots_) {
        const TwitchFarmStream stream = streams_.value(login);
        result.append(QJsonObject{
            {QStringLiteral("login"), login},
            {QStringLiteral("broadcast_id"), stream.broadcastId},
            {QStringLiteral("game_name"), stream.gameName},
            {QStringLiteral("title"), stream.title},
            {QStringLiteral("viewer_count"), stream.viewerCount}
        });
    }
    emit activeSlotsChanged(result);
    if (running_)
        emit statusChanged(activeSlots_.isEmpty()
            ? QStringLiteral("Ожидаю онлайн-каналы Twitch…")
            : QStringLiteral("Twitch-фарм · активных слотов: %1/2").arg(activeSlots_.size()));
}

void TwitchFarmEngine::connectEventSub()
{
    if (!running_ || accessToken_.isEmpty())
        return;
    if (eventSubSocket_.state() != QAbstractSocket::UnconnectedState)
        return;

    eventSubReconnectUrl_.clear();
    eventSubSessionId_.clear();
    eventSubSubscribedChannels_.clear();
    eventSubSessionTransferPending_ = false;
    emit logMessage(QStringLiteral("EventSub: подключаюсь к официальному Twitch WebSocket для событий рейдов."));
    eventSubSocket_.open(QUrl(QStringLiteral("wss://eventsub.wss.twitch.tv/ws")));
}

void TwitchFarmEngine::subscribeRaidEvents()
{
    if (!running_ || eventSubSessionId_.isEmpty()
        || eventSubSocket_.state() != QAbstractSocket::ConnectedState)
        return;

    for (const QString &login : onlineChannels_) {
        const TwitchFarmStream stream = streams_.value(login);
        if (!stream.userId.isEmpty() && !eventSubSubscribedChannels_.contains(login))
            subscribeRaidEvent(login, stream.userId);
    }
}

void TwitchFarmEngine::subscribeRaidEvent(const QString &login, const QString &broadcasterId)
{
    if (login.isEmpty() || broadcasterId.isEmpty() || eventSubSessionId_.isEmpty())
        return;
    if (eventSubSubscribedChannels_.contains(login))
        return;

    eventSubSubscribedChannels_.insert(login);
    const QJsonObject payload{
        {QStringLiteral("type"), QStringLiteral("channel.raid")},
        {QStringLiteral("version"), QStringLiteral("1")},
        {QStringLiteral("condition"), QJsonObject{
            {QStringLiteral("from_broadcaster_user_id"), broadcasterId}
        }},
        {QStringLiteral("transport"), QJsonObject{
            {QStringLiteral("method"), QStringLiteral("websocket")},
            {QStringLiteral("session_id"), eventSubSessionId_}
        }}
    };

    QNetworkRequest request(QUrl(QStringLiteral("https://api.twitch.tv/helix/eventsub/subscriptions")));
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("Authorization", QByteArray("Bearer ") + accessToken_.toUtf8());
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    request.setRawHeader("Accept", "application/json");
    request.setRawHeader("User-Agent", "Twitch-Farming-WebView2");

    QNetworkReply *reply = network_.post(request, QJsonDocument(payload).toJson(QJsonDocument::Compact));
    connect(reply, &QNetworkReply::finished, this, [this, reply, login] {
        const int status = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const QString body = QString::fromUtf8(reply->readAll());
        const QNetworkReply::NetworkError networkError = reply->error();
        const QString error = reply->errorString();
        reply->deleteLater();
        if (status == 202 && networkError == QNetworkReply::NoError) {
            emit logMessage(QStringLiteral("EventSub: подписка на входящие рейды для @%1 активна.").arg(login));
            return;
        }
        emit logMessage(QStringLiteral("EventSub: не удалось подписаться на рейды для @%1 · HTTP %2 · сетевой код %3 · %4 · %5")
            .arg(login).arg(status).arg(static_cast<int>(networkError)).arg(error, body.left(500)));
    });
}

void TwitchFarmEngine::handleEventSubMessage(const QString &message)
{
    QJsonParseError parseError{};
    const QJsonDocument document = QJsonDocument::fromJson(message.toUtf8(), &parseError);
    if (!document.isObject()) {
        emit logMessage(QStringLiteral("EventSub: получено некорректное JSON-сообщение · %1").arg(parseError.errorString()));
        return;
    }

    const QJsonObject root = document.object();
    const QJsonObject metadata = root.value(QStringLiteral("metadata")).toObject();
    const QJsonObject payload = root.value(QStringLiteral("payload")).toObject();
    const QString messageType = metadata.value(QStringLiteral("message_type")).toString();

    if (messageType == QStringLiteral("session_welcome")) {
        const QJsonObject session = payload.value(QStringLiteral("session")).toObject();
        eventSubSessionId_ = session.value(QStringLiteral("id")).toString();
        if (eventSubSessionId_.isEmpty()) {
            emit logMessage(QStringLiteral("EventSub: Twitch прислал welcome без session ID."));
            return;
        }
        emit logMessage(QStringLiteral("EventSub: сессия установлена · ID %1 · keepalive %2 сек.")
            .arg(eventSubSessionId_)
            .arg(session.value(QStringLiteral("keepalive_timeout_seconds")).toInt()));
        if (eventSubSessionTransferPending_) {
            eventSubSessionTransferPending_ = false;
        } else {
            eventSubSubscribedChannels_.clear();
            subscribeRaidEvents();
        }
        return;
    }

    if (messageType == QStringLiteral("session_keepalive"))
        return;

    if (messageType == QStringLiteral("session_reconnect")) {
        const QJsonObject session = payload.value(QStringLiteral("session")).toObject();
        eventSubReconnectUrl_ = session.value(QStringLiteral("reconnect_url")).toString();
        if (eventSubReconnectUrl_.isEmpty()) {
            emit logMessage(QStringLiteral("EventSub: сервер запросил reconnect без URL · выполняю обычное переподключение."));
            eventSubSubscribedChannels_.clear();
            eventSubSessionId_.clear();
            eventSubSocket_.close();
            return;
        }
        eventSubSessionTransferPending_ = true;
        emit logMessage(QStringLiteral("EventSub: Twitch запрашивает безопасную передачу WebSocket-сессии."));
        eventSubSocket_.close();
        return;
    }

    if (messageType == QStringLiteral("revocation")) {
        const QJsonObject subscription = payload.value(QStringLiteral("subscription")).toObject();
        emit logMessage(QStringLiteral("EventSub: Twitch отозвал подписку %1 · %2.")
            .arg(subscription.value(QStringLiteral("type")).toString(),
                 subscription.value(QStringLiteral("status")).toString()));
        return;
    }

    if (messageType != QStringLiteral("notification"))
        return;

    const QJsonObject subscription = payload.value(QStringLiteral("subscription")).toObject();
    const QString subscriptionType = subscription.value(QStringLiteral("type")).toString();
    const QJsonObject event = payload.value(QStringLiteral("event")).toObject();
    if (subscriptionType == QStringLiteral("channel.raid")) {
        const QString messageId = metadata.value(QStringLiteral("message_id")).toString();
        if (!messageId.isEmpty() && handledRaidIds_.contains(messageId))
            return;
        if (!messageId.isEmpty()) {
            handledRaidIds_.insert(messageId);
            if (handledRaidIds_.size() > 500)
                handledRaidIds_.clear();
        }

        const QString fromLogin = event.value(QStringLiteral("from_broadcaster_user_login")).toString();
        const QString fromName = event.value(QStringLiteral("from_broadcaster_user_name")).toString(fromLogin);
        const QString toLogin = event.value(QStringLiteral("to_broadcaster_user_login")).toString();
        const QString toName = event.value(QStringLiteral("to_broadcaster_user_name")).toString(toLogin);
        const int viewers = event.value(QStringLiteral("viewers")).toInt();
        emit logMessage(QStringLiteral("РЕЙД: @%1 → @%2 · %3 зрителей.")
            .arg(fromName.isEmpty() ? fromLogin : fromName,
                 toName.isEmpty() ? toLogin : toName)
            .arg(viewers));
        return;
    }

    emit logMessage(QStringLiteral("EventSub: событие %1 от Twitch.").arg(subscriptionType));
}

void TwitchFarmEngine::watchActiveSlots()
{
    if (!running_)
        return;
    for (const QString &login : activeSlots_) {
        TwitchFarmStream *stream = streams_.contains(login) ? &streams_[login] : nullptr;
        if (!stream)
            continue;
        if (stream->hlsUrl.isEmpty())
            requestPlaybackToken(login);
        else if (!stream->playlistLoading)
            fetchMediaPlaylist(login, stream->hlsUrl);
    }
}

void TwitchFarmEngine::requestGraphql(const QJsonObject &payload, std::function<void(const QJsonObject &, const QString &)> callback)
{
    QNetworkRequest request(QUrl(QStringLiteral("https://gql.twitch.tv/gql")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    request.setRawHeader("Authorization", QByteArray("OAuth ") + accessToken_.toUtf8());
    request.setRawHeader("Client-Id", clientId.toUtf8());
    request.setRawHeader("Client-Session-Id", clientSessionId_.toUtf8());
    request.setRawHeader("Client-Version", clientVersion.toUtf8());
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    request.setRawHeader("X-Device-Id", deviceId_.toUtf8());

    QNetworkReply *reply = network_.post(request, QJsonDocument(payload).toJson(QJsonDocument::Compact));
    connect(reply, &QNetworkReply::finished, this, [reply, callback = std::move(callback)] {
        const QByteArray body = reply->readAll();
        const QJsonDocument document = QJsonDocument::fromJson(body);
        QString error;
        if (reply->error() != QNetworkReply::NoError)
            error = QStringLiteral("%1 · HTTP %2").arg(reply->errorString()).arg(reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt());
        else if (!document.isObject())
            error = QStringLiteral("Twitch GraphQL вернул некорректный JSON.");
        const QJsonObject object = document.object();
        reply->deleteLater();
        callback(object, error);
    });
}

void TwitchFarmEngine::cancelPendingPredictions()
{
    for (auto it = predictionTimers_.begin(); it != predictionTimers_.end(); ++it) {
        if (it.value()) {
            it.value()->stop();
            it.value()->deleteLater();
        }
    }
    predictionTimers_.clear();
    pendingPredictionEvents_.clear();
    predictionBetChecks_.clear();
    ++predictionGeneration_;
}

void TwitchFarmEngine::pollPredictions()
{
    if (!running_ || !predictionsEnabled_ || activeSlots_.isEmpty())
        return;

    for (const QString &login : activeSlots_) {
        if (predictionRequests_.contains(login))
            continue;

        predictionRequests_.insert(login);
        const int generation = predictionGeneration_;
        const QJsonObject payload{
            {QStringLiteral("operationName"), QStringLiteral("ChannelPointsPredictionContext")},
            {QStringLiteral("variables"), QJsonObject{
                {QStringLiteral("count"), 1},
                {QStringLiteral("channelLogin"), login}
            }},
            {QStringLiteral("extensions"), QJsonObject{
                {QStringLiteral("persistedQuery"), QJsonObject{
                    {QStringLiteral("version"), 1},
                    {QStringLiteral("sha256Hash"), QStringLiteral("beb846598256b75bd7c1fe54a80431335996153e358ca9c7837ce7bb83d7d383")}
                }}
            }}
        };

        requestGraphql(payload, [this, login, generation](const QJsonObject &response, const QString &error) {
            predictionRequests_.remove(login);
            if (generation != predictionGeneration_ || !running_ || !predictionsEnabled_)
                return;
            if (!error.isEmpty()) {
                emit logMessage(QStringLiteral("Prediction poll failed for @%1: %2").arg(login, error));
                return;
            }

            const QJsonObject data = response.value(QStringLiteral("data")).toObject();
            QJsonObject channel = data.value(QStringLiteral("community")).toObject().value(QStringLiteral("channel")).toObject();
            if (channel.isEmpty())
                channel = data.value(QStringLiteral("channel")).toObject();
            for (const QJsonValue &value : channel.value(QStringLiteral("activePredictionEvents")).toArray()) {
                const QJsonObject event = value.toObject();
                if (event.value(QStringLiteral("status")).toString(QStringLiteral("ACTIVE")) == QStringLiteral("ACTIVE"))
                    handlePredictionEvent(login, event);
            }
        });
    }
}

void TwitchFarmEngine::handlePredictionEvent(const QString &login, const QJsonObject &event)
{
    if (!running_ || !predictionsEnabled_)
        return;

    const QString eventId = event.value(QStringLiteral("id")).toString();
    if (eventId.isEmpty())
        return;
    const QString key = login + QLatin1Char('|') + eventId;
    if (handledPredictionIds_.contains(key))
        return;

    pendingPredictionEvents_.insert(key, event);
    if (!predictionTimers_.contains(key))
        schedulePrediction(login, eventId, event);
}

void TwitchFarmEngine::schedulePrediction(const QString &login, const QString &eventId, const QJsonObject &event)
{
    const QString key = login + QLatin1Char('|') + eventId;
    const QString createdText = event.value(QStringLiteral("createdAt")).toString();
    QDateTime created = QDateTime::fromString(createdText, Qt::ISODateWithMs);
    if (!created.isValid())
        created = QDateTime::fromString(createdText, Qt::ISODate);
    const double windowSeconds = event.value(QStringLiteral("predictionWindowSeconds")).toDouble();
    if (!created.isValid() || windowSeconds <= 0.0)
        return;

    const double delay = predictionSettings_.value(QStringLiteral("delay")).toDouble(6.0);
    const QString mode = predictionSettings_.value(QStringLiteral("delay_mode")).toString(QStringLiteral("FROM_END")).toUpper();
    double targetSeconds = windowSeconds;
    if (mode == QStringLiteral("FROM_START")) {
        targetSeconds = qMin(delay, windowSeconds);
    } else if (mode == QStringLiteral("FROM_END")) {
        targetSeconds = qMax(windowSeconds - delay, 0.0);
    } else if (mode == QStringLiteral("PERCENTAGE")) {
        targetSeconds = windowSeconds * delay;
    }

    const QDateTime target = created.addMSecs(qRound64(targetSeconds * 1000.0));
    const QDateTime end = created.addMSecs(qRound64(windowSeconds * 1000.0));
    const QDateTime now = QDateTime::currentDateTimeUtc();
    if (end <= now)
        return;

    const qint64 remaining = qMax<qint64>(0, now.msecsTo(target));
    QTimer *timer = new QTimer(this);
    timer->setSingleShot(true);
    predictionTimers_.insert(key, timer);
    connect(timer, &QTimer::timeout, this, [this, timer, key, login, eventId] {
        predictionTimers_.remove(key);
        timer->deleteLater();
        if (!running_ || !predictionsEnabled_ || handledPredictionIds_.contains(key))
            return;
        refreshPredictionBeforeBet(login, eventId);
    });
    timer->start(static_cast<int>(qMin<qint64>(remaining, 2147483000)));
    emit logMessage(QStringLiteral("Prediction @%1 scheduled in %2 sec: %3")
        .arg(login)
        .arg(remaining / 1000.0, 0, 'f', 1)
        .arg(event.value(QStringLiteral("title")).toString()));
}

void TwitchFarmEngine::refreshPredictionBeforeBet(const QString &login, const QString &eventId)
{
    const QString key = login + QLatin1Char('|') + eventId;
    if (!running_ || !predictionsEnabled_ || predictionBetChecks_.contains(key) || handledPredictionIds_.contains(key))
        return;

    predictionBetChecks_.insert(key);
    const int generation = predictionGeneration_;
    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("ChannelPointsPredictionContext")},
        {QStringLiteral("variables"), QJsonObject{
            {QStringLiteral("count"), 1},
            {QStringLiteral("channelLogin"), login}
        }},
        {QStringLiteral("extensions"), QJsonObject{
            {QStringLiteral("persistedQuery"), QJsonObject{
                {QStringLiteral("version"), 1},
                {QStringLiteral("sha256Hash"), QStringLiteral("beb846598256b75bd7c1fe54a80431335996153e358ca9c7837ce7bb83d7d383")}
            }}
        }}
    };

    requestGraphql(payload, [this, login, eventId, key](const QJsonObject &response, const QString &error) {
        predictionBetChecks_.remove(key);
        if (!running_ || !predictionsEnabled_ || handledPredictionIds_.contains(key))
            return;
        if (!error.isEmpty()) {
            handledPredictionIds_.insert(key);
            emit logMessage(QStringLiteral("Prediction confirmation failed for @%1: %2").arg(login, error));
            return;
        }

        const QJsonObject data = response.value(QStringLiteral("data")).toObject();
        QJsonObject channel = data.value(QStringLiteral("community")).toObject().value(QStringLiteral("channel")).toObject();
        if (channel.isEmpty())
            channel = data.value(QStringLiteral("channel")).toObject();

        QJsonObject currentEvent;
        for (const QJsonValue &value : channel.value(QStringLiteral("activePredictionEvents")).toArray()) {
            const QJsonObject candidate = value.toObject();
            if (candidate.value(QStringLiteral("id")).toString() == eventId) {
                currentEvent = candidate;
                break;
            }
        }

        if (currentEvent.isEmpty() || currentEvent.value(QStringLiteral("status")).toString(QStringLiteral("ACTIVE")) != QStringLiteral("ACTIVE")) {
            handledPredictionIds_.insert(key);
            pendingPredictionEvents_.remove(key);
            emit logMessage(QStringLiteral("Prediction for @%1 is no longer active; bet skipped.").arg(login));
            return;
        }

        placePrediction(login, currentEvent);
    });
}

void TwitchFarmEngine::placePrediction(const QString &login, const QJsonObject &event)
{
    const QString eventId = event.value(QStringLiteral("id")).toString();
    const QString key = login + QLatin1Char('|') + eventId;
    if (handledPredictionIds_.contains(key))
        return;

    if (!channelPoints_.contains(login)) {
        emit logMessage(QStringLiteral("Waiting for channel points balance for @%1 before placing the prediction.").arg(login));
        QTimer::singleShot(1000, this, [this, login, eventId] {
            refreshPredictionBeforeBet(login, eventId);
        });
        return;
    }

    const int balance = channelPoints_.value(login, 0);
    const QJsonArray outcomes = event.value(QStringLiteral("outcomes")).toArray();
    const PredictionDecision decision = PredictionBet::calculate(outcomes, predictionSettings_, balance);
    if (!decision.valid) {
        handledPredictionIds_.insert(key);
        pendingPredictionEvents_.remove(key);
        emit logMessage(QStringLiteral("Prediction skipped for @%1 · %2").arg(login, decision.reason));
        return;
    }

    handledPredictionIds_.insert(key);
    pendingPredictionEvents_.remove(key);
    emit logMessage(QStringLiteral("Placing %1 points on \"%2\" for @%3 · %4")
        .arg(decision.amount)
        .arg(decision.outcomeTitle)
        .arg(login)
        .arg(event.value(QStringLiteral("title")).toString()));

    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("MakePrediction")},
        {QStringLiteral("variables"), QJsonObject{
            {QStringLiteral("input"), QJsonObject{
                {QStringLiteral("eventID"), eventId},
                {QStringLiteral("outcomeID"), decision.outcomeId},
                {QStringLiteral("points"), decision.amount},
                {QStringLiteral("transactionID"), QUuid::createUuid().toString(QUuid::Id128)}
            }}
        }},
        {QStringLiteral("extensions"), QJsonObject{
            {QStringLiteral("persistedQuery"), QJsonObject{
                {QStringLiteral("version"), 1},
                {QStringLiteral("sha256Hash"), QStringLiteral("b44682ecc88358817009f20e69d75081b1e58825bb40aa53d5dbadcc17c881d8")}
            }}
        }}
    };

    requestGraphql(payload, [this, login, eventId, amount = decision.amount](const QJsonObject &response, const QString &error) {
        if (!error.isEmpty()) {
            emit logMessage(QStringLiteral("Prediction bet request failed for @%1: %2").arg(login, error));
            return;
        }

        const QJsonObject operation = response.value(QStringLiteral("data")).toObject().value(QStringLiteral("makePrediction")).toObject();
        if (operation.isEmpty() || !operation.contains(QStringLiteral("error"))) {
            emit logMessage(QStringLiteral("Twitch did not confirm the prediction bet for @%1.").arg(login));
            return;
        }
        const QJsonValue operationError = operation.value(QStringLiteral("error"));
        if (!operationError.isNull() && !operationError.isUndefined()) {
            const QJsonObject errorObject = operationError.toObject();
            const QString reason = errorObject.value(QStringLiteral("code")).toString(errorObject.value(QStringLiteral("message")).toString(QStringLiteral("Twitch rejected the bet.")));
            emit logMessage(QStringLiteral("Prediction bet rejected for @%1: %2").arg(login, reason));
            return;
        }

        const int updatedBalance = qMax(0, channelPoints_.value(login, 0) - amount);
        channelPoints_.insert(login, updatedBalance);
        emit channelPointsChanged(login, updatedBalance);
        emit logMessage(QStringLiteral("Prediction bet accepted for @%1 · %2 points · event %3").arg(login).arg(amount).arg(eventId));
    });
}

void TwitchFarmEngine::requestPlaybackToken(const QString &login)
{
    if (!running_ || !streams_.contains(login))
        return;
    TwitchFarmStream &stream = streams_[login];
    if (stream.playbackLoading)
        return;
    stream.playbackLoading = true;

    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("PlaybackAccessToken")},
        {QStringLiteral("variables"), QJsonObject{
            {QStringLiteral("login"), login},
            {QStringLiteral("isLive"), true},
            {QStringLiteral("isVod"), false},
            {QStringLiteral("vodID"), QString()},
            {QStringLiteral("playerType"), QStringLiteral("site")},
            {QStringLiteral("platform"), QStringLiteral("web")}
        }},
        {QStringLiteral("extensions"), QJsonObject{
            {QStringLiteral("persistedQuery"), QJsonObject{
                {QStringLiteral("version"), 1},
                {QStringLiteral("sha256Hash"), QStringLiteral("ed230aa1e33e07eebb8928504583da78a5173989fadfb1ac94be06a04f3cdbe9")}
            }}
        }}
    };

    requestGraphql(payload, [this, login](const QJsonObject &response, const QString &error) {
        if (!streams_.contains(login))
            return;
        streams_[login].playbackLoading = false;
        if (!error.isEmpty()) {
            emit logMessage(QStringLiteral("Playback token error for @%1: %2").arg(login, error));
            return;
        }
        const QJsonObject token = response.value(QStringLiteral("data")).toObject().value(QStringLiteral("streamPlaybackAccessToken")).toObject();
        const QString signature = token.value(QStringLiteral("signature")).toString();
        const QString value = token.value(QStringLiteral("value")).toString();
        if (signature.isEmpty() || value.isEmpty()) {
            emit logMessage(QStringLiteral("Twitch did not return playback token for @%1.").arg(login));
            return;
        }
        fetchMasterPlaylist(login, signature, value);
    });
}

void TwitchFarmEngine::fetchMasterPlaylist(const QString &login, const QString &signature, const QString &token)
{
    if (!running_ || !streams_.contains(login))
        return;

    QUrl url(QStringLiteral("https://usher.ttvnw.net/api/channel/hls/%1.m3u8").arg(login));
    QUrlQuery query;
    query.addQueryItem(QStringLiteral("sig"), signature);
    query.addQueryItem(QStringLiteral("token"), token);
    url.setQuery(query);

    QNetworkRequest request(url);
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    QNetworkReply *reply = network_.get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply, login] {
        const QByteArray body = reply->readAll();
        const QUrl base = reply->url();
        const QStringList variants = parseMasterPlaylist(QString::fromUtf8(body), base);
        reply->deleteLater();
        if (variants.isEmpty()) {
            emit logMessage(QStringLiteral("HLS master playlist unavailable for @%1.").arg(login));
            return;
        }
        if (streams_.contains(login)) {
            streams_[login].hlsUrl = QUrl(variants.last());
            fetchMediaPlaylist(login, streams_[login].hlsUrl);
        }
    });
}

QStringList TwitchFarmEngine::parseMasterPlaylist(const QString &text, const QUrl &baseUrl) const
{
    QStringList result;
    const QStringList lines = text.split(QRegularExpression(QStringLiteral("[\r\n]+")), Qt::SkipEmptyParts);
    bool nextIsUrl = false;
    for (const QString &raw : lines) {
        const QString line = raw.trimmed();
        if (line.isEmpty())
            continue;
        if (line.startsWith(QStringLiteral("#EXT-X-STREAM-INF:"))) {
            nextIsUrl = true;
            continue;
        }
        if (line.startsWith('#'))
            continue;
        if (nextIsUrl) {
            result.append(baseUrl.resolved(QUrl(line)).toString());
            nextIsUrl = false;
        }
    }
    return result;
}

QStringList TwitchFarmEngine::parseMediaPlaylist(const QString &text, const QUrl &baseUrl) const
{
    QStringList result;
    const QStringList lines = text.split(QRegularExpression(QStringLiteral("[\r\n]+")), Qt::SkipEmptyParts);
    bool nextIsUrl = false;
    for (const QString &raw : lines) {
        const QString line = raw.trimmed();
        if (line.isEmpty())
            continue;
        if (line.startsWith(QStringLiteral("#EXTINF:"))) {
            nextIsUrl = true;
            continue;
        }
        if (line.startsWith('#'))
            continue;
        if (nextIsUrl) {
            result.append(baseUrl.resolved(QUrl(line)).toString());
            nextIsUrl = false;
        }
    }
    return result;
}

void TwitchFarmEngine::fetchMediaPlaylist(const QString &login, const QUrl &url)
{
    if (!running_ || !streams_.contains(login))
        return;
    TwitchFarmStream &stream = streams_[login];
    if (stream.playlistLoading)
        return;
    stream.playlistLoading = true;

    QNetworkRequest request(url);
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    QNetworkReply *reply = network_.get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply, login] {
        const QByteArray body = reply->readAll();
        const QUrl base = reply->url();
        const bool failed = reply->error() != QNetworkReply::NoError;
        const QStringList segments = parseMediaPlaylist(QString::fromUtf8(body), base);
        reply->deleteLater();
        if (!streams_.contains(login))
            return;
        streams_[login].playlistLoading = false;
        if (failed || segments.isEmpty()) {
            streams_[login].hlsUrl.clear();
            return;
        }
        markPlaylistSegments(login, base, segments);
    });
}

void TwitchFarmEngine::markPlaylistSegments(const QString &login, const QUrl &baseUrl, const QStringList &segments)
{
    Q_UNUSED(baseUrl);
    if (!running_ || !streams_.contains(login))
        return;

    for (const QString &segment : segments) {
        TwitchFarmStream &stream = streams_[login];
        if (stream.watchedSegments.contains(segment))
            continue;

        QNetworkRequest request{QUrl(segment)};
        request.setRawHeader("User-Agent", userAgent.toUtf8());
        QNetworkReply *reply = network_.head(request);
        connect(reply, &QNetworkReply::finished, this, [this, reply, login, segment] {
            const int status = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
            const bool success = reply->error() == QNetworkReply::NoError && status == 200;
            reply->deleteLater();
            if (!success || !streams_.contains(login))
                return;

            TwitchFarmStream &stream = streams_[login];
            stream.watchedSegments.insert(segment);
            stream.watchedSegmentOrder.append(segment);
            stream.lastSegmentAt = QDateTime::currentSecsSinceEpoch();
            if (stream.watchedSegmentOrder.size() > 256) {
                stream.watchedSegments.remove(stream.watchedSegmentOrder.takeFirst());
            }
        });
    }
}

void TwitchFarmEngine::ensureSpadeUrl(const QString &login)
{
    if (!running_ || !streams_.contains(login))
        return;
    TwitchFarmStream &stream = streams_[login];
    if (!stream.spadeUrl.isEmpty() || stream.spadeLoading)
        return;
    const qint64 now = QDateTime::currentSecsSinceEpoch();
    if (now - stream.lastSpadeAttempt < 60)
        return;
    stream.lastSpadeAttempt = now;
    stream.spadeLoading = true;

    QNetworkRequest request(QUrl(QStringLiteral("https://www.twitch.tv/%1").arg(login)));
    request.setRawHeader("User-Agent", spadeUserAgent.toUtf8());
    QNetworkReply *reply = network_.get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply, login] {
        const QString html = QString::fromUtf8(reply->readAll());
        reply->deleteLater();
        if (!streams_.contains(login))
            return;
        QRegularExpression settingsPattern(QStringLiteral("(https://static\\.twitchcdn\\.net/config/settings.*?\\.js|https://assets\\.twitch\\.tv/config/settings.*?\\.js)"));
        const QRegularExpressionMatch match = settingsPattern.match(html);
        if (!match.hasMatch()) {
            streams_[login].spadeLoading = false;
            return;
        }

        QNetworkRequest settingsRequest(QUrl(match.captured(1)));
        settingsRequest.setRawHeader("User-Agent", spadeUserAgent.toUtf8());
        QNetworkReply *settingsReply = network_.get(settingsRequest);
        connect(settingsReply, &QNetworkReply::finished, this, [this, settingsReply, login] {
            const QString script = QString::fromUtf8(settingsReply->readAll());
            settingsReply->deleteLater();
            if (!streams_.contains(login))
                return;
            QRegularExpression spadePattern(QStringLiteral("\"spade_url\":\"(.*?)\""));
            const QRegularExpressionMatch spadeMatch = spadePattern.match(script);
            streams_[login].spadeLoading = false;
            if (spadeMatch.hasMatch()) {
                streams_[login].spadeUrl = spadeMatch.captured(1).replace(QStringLiteral("\\/"), QStringLiteral("/"));
                emit logMessage(QStringLiteral("Spade endpoint ready for @%1.").arg(login));
            }
        });
    });
}

void TwitchFarmEngine::sendMinuteWatched()
{
    if (!running_)
        return;
    for (const QString &login : activeSlots_) {
        if (!streams_.contains(login))
            continue;
        ensureSpadeUrl(login);
        if (!streams_[login].spadeUrl.isEmpty())
            sendSpadeEvent(login);
        else
            emit logMessage(QStringLiteral("Ожидание Spade endpoint для @%1; minute-watched пока не отправлен.").arg(login));
    }
}

void TwitchFarmEngine::sendSpadeEvent(const QString &login)
{
    if (!running_ || !streams_.contains(login))
        return;
    TwitchFarmStream &stream = streams_[login];
    if (stream.broadcastId.isEmpty() || stream.userId.isEmpty() || stream.gameId.isEmpty() || stream.gameName.isEmpty())
        return;
    if (stream.lastSegmentAt == 0 || QDateTime::currentSecsSinceEpoch() - stream.lastSegmentAt > 90)
        return;

    const QJsonObject properties{
        {QStringLiteral("channel_id"), stream.userId},
        {QStringLiteral("broadcast_id"), stream.broadcastId},
        {QStringLiteral("channel"), login},
        {QStringLiteral("client_time"), QDateTime::currentDateTimeUtc().toString(QStringLiteral("yyyy-MM-dd'T'HH:mm:ss'Z'"))},
        {QStringLiteral("game"), stream.gameName},
        {QStringLiteral("game_id"), stream.gameId},
        {QStringLiteral("hidden"), false},
        {QStringLiteral("is_live"), true},
        {QStringLiteral("live"), true},
        {QStringLiteral("location"), QStringLiteral("channel")},
        {QStringLiteral("logged_in"), true},
        {QStringLiteral("minutes_logged"), 1},
        {QStringLiteral("muted"), false},
        {QStringLiteral("player"), QStringLiteral("site")},
        {QStringLiteral("user_id"), userId_.toLongLong()}
    };
    const QJsonArray payload{QJsonObject{
        {QStringLiteral("event"), QStringLiteral("minute-watched")},
        {QStringLiteral("properties"), properties}
    }};
    const QByteArray encoded = QJsonDocument(payload).toJson(QJsonDocument::Compact).toBase64();
    QUrlQuery form;
    form.addQueryItem(QStringLiteral("data"), QString::fromLatin1(encoded));

    QNetworkRequest request(QUrl(stream.spadeUrl));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/x-www-form-urlencoded"));
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    QNetworkReply *reply = network_.post(request, form.query(QUrl::FullyEncoded).toUtf8());
    stream.lastMinuteSent = QDateTime::currentSecsSinceEpoch();

    connect(reply, &QNetworkReply::finished, this, [this, reply, login] {
        const int status = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const bool success = reply->error() == QNetworkReply::NoError && status == 204;
        const QString error = reply->errorString();
        reply->deleteLater();
        if (success)
            emit logMessage(QStringLiteral("Minute-watched accepted for @%1.").arg(login));
        else
            emit logMessage(QStringLiteral("Minute-watched failed for @%1: %2 · HTTP %3").arg(login, error).arg(status));
    });
}
