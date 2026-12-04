#include "twitchfarmengine.h"

#include <QDateTime>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QNetworkRequest>
#include <QRegularExpression>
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

    connect(&pollTimer_, &QTimer::timeout, this, [this] {
        refreshStreams();
        watchActiveSlots();
    });
    connect(&minuteTimer_, &QTimer::timeout, this, &TwitchFarmEngine::sendMinuteWatched);
    connect(&rotationTimer_, &QTimer::timeout, this, [this] {
        chooseSlots(true);
        watchActiveSlots();
    });
}

void TwitchFarmEngine::setCredentials(const QString &accessToken, const QString &userId)
{
    accessToken_ = accessToken;
    userId_ = userId;
}

void TwitchFarmEngine::setChannels(const QStringList &channels)
{
    configuredChannels_.clear();
    for (const QString &raw : channels) {
        const QString login = raw.trimmed().toLower();
        if (!login.isEmpty() && !login.startsWith(QStringLiteral("kick:")) && !configuredChannels_.contains(login))
            configuredChannels_.append(login);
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
    emit logMessage(QStringLiteral("Twitch farming started."));
    pollTimer_.start();
    minuteTimer_.start();
    rotationTimer_.start();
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
    activeSlots_.clear();
    publishSlots();
    emit statusChanged(QStringLiteral("Twitch-фарм остановлен."));
    emit logMessage(QStringLiteral("Twitch farming stopped."));
}

bool TwitchFarmEngine::isRunning() const
{
    return running_;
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

        onlineChannels_ = online;
        chooseSlots(false);
        reply->deleteLater();
    });
}

void TwitchFarmEngine::chooseSlots(bool rotate)
{
    if (!running_)
        return;

    QStringList available;
    for (const QString &login : onlineChannels_) {
        if (streams_.contains(login))
            available.append(login);
    }

    if (available.isEmpty()) {
        activeSlots_.clear();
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

    publishSlots();
    watchActiveSlots();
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
