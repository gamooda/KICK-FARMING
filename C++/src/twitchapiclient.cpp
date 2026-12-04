#include "twitchapiclient.h"

#include <QHash>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QUrl>
#include <QUrlQuery>
#include <QUuid>

namespace {
const QString clientId = QStringLiteral("ue6666qo983tsx6so1t0vnawi233wa");
}

TwitchApiClient::TwitchApiClient(QObject *parent)
    : QObject(parent)
{
    deviceId_ = QUuid::createUuid().toString(QUuid::Id128);
    clientSessionId_ = QUuid::createUuid().toString(QUuid::Id128);
}

void TwitchApiClient::setCredentials(const QString &accessToken, const QString &userId)
{
    accessToken_ = accessToken;
    userId_ = userId;
}

QNetworkRequest TwitchApiClient::makeRequest(const QUrl &url) const
{
    QNetworkRequest request(url);
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("Authorization", QByteArray("Bearer ") + accessToken_.toUtf8());
    request.setRawHeader("User-Agent", "Twitch-Farming-Cpp/0.1");
    request.setRawHeader("Accept", "application/json");
    return request;
}

void TwitchApiClient::requestJson(const QUrl &url, JsonCallback callback)
{
    QNetworkReply *reply = network_.get(makeRequest(url));
    connect(reply, &QNetworkReply::finished, this, [reply, callback = std::move(callback)] {
        const QByteArray body = reply->readAll();
        const QJsonDocument document = QJsonDocument::fromJson(body);
        QString error;
        if (reply->error() != QNetworkReply::NoError) {
            error = QStringLiteral("%1 · HTTP %2").arg(reply->errorString()).arg(reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt());
        } else if (!document.isObject()) {
            error = QStringLiteral("Twitch вернул некорректный JSON.");
        }
        const QJsonObject object = document.object();
        reply->deleteLater();
        callback(object, error);
    });
}

void TwitchApiClient::requestGraphql(const QJsonObject &payload, JsonCallback callback)
{
    QNetworkRequest request(QUrl(QStringLiteral("https://gql.twitch.tv/gql")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    request.setRawHeader("Authorization", QByteArray("OAuth ") + accessToken_.toUtf8());
    request.setRawHeader("Client-Id", clientId.toUtf8());
    request.setRawHeader("Client-Session-Id", clientSessionId_.toUtf8());
    request.setRawHeader("Client-Version", "ef928475-9403-42f2-8a34-55784bd08e16");
    request.setRawHeader("User-Agent", "Mozilla/5.0 (Linux; Android 7.1; Smart Box C1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36");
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

void TwitchApiClient::fetchChannelPoints(const QString &channelLogin)
{
    const QString login = channelLogin.trimmed().toLower();
    if (accessToken_.isEmpty() || login.isEmpty())
        return;

    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("ChannelPointsContext")},
        {QStringLiteral("variables"), QJsonObject{{QStringLiteral("channelLogin"), login}}},
        {QStringLiteral("extensions"), QJsonObject{
            {QStringLiteral("persistedQuery"), QJsonObject{
                {QStringLiteral("version"), 1},
                {QStringLiteral("sha256Hash"), QStringLiteral("374314de591e69925fce3ddc2bcf085796f56ebb8cad67a0daa3165c03adc345")}
            }}
        }}
    };

    requestGraphql(payload, [this, login](const QJsonObject &response, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Channel Points · @%1: %2").arg(login, error));
            return;
        }

        const QJsonObject data = response.value(QStringLiteral("data")).toObject();
        const QJsonObject community = data.value(QStringLiteral("community")).toObject();
        const QJsonObject channel = community.value(QStringLiteral("channel")).toObject();
        const QJsonObject self = channel.value(QStringLiteral("self")).toObject();
        const QJsonObject points = self.value(QStringLiteral("communityPoints")).toObject();
        if (points.isEmpty()) {
            emit errorOccurred(QStringLiteral("Twitch не вернул баланс Channel Points для @%1.").arg(login));
            return;
        }

        const int balance = qMax(0, points.value(QStringLiteral("balance")).toInt());
        const QString channelId = channel.value(QStringLiteral("id")).toString();
        const QJsonObject availableClaim = points.value(QStringLiteral("availableClaim")).toObject();
        const QString claimId = availableClaim.value(QStringLiteral("id")).toString();
        if (!claimId.isEmpty() && !channelId.isEmpty())
            claimChannelBonus(channelId, claimId);

        fetchChannelPointsBranding(login, balance);
    });
}

void TwitchApiClient::claimChannelBonus(const QString &channelId, const QString &claimId)
{
    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("ClaimCommunityPoints")},
        {QStringLiteral("variables"), QJsonObject{
            {QStringLiteral("input"), QJsonObject{
                {QStringLiteral("channelID"), channelId},
                {QStringLiteral("claimID"), claimId}
            }}
        }},
        {QStringLiteral("extensions"), QJsonObject{
            {QStringLiteral("persistedQuery"), QJsonObject{
                {QStringLiteral("version"), 1},
                {QStringLiteral("sha256Hash"), QStringLiteral("46aaeebe02c99afdf4fc97c7c0cba964124bf6b0af229395f1f6d1feed05b3d0")}
            }}
        }}
    };

    requestGraphql(payload, [this](const QJsonObject &, const QString &error) {
        if (!error.isEmpty())
            emit errorOccurred(QStringLiteral("Не удалось забрать бонус Channel Points: %1").arg(error));
    });
}

void TwitchApiClient::fetchChannelPointsBranding(const QString &login, int balance)
{
    const QString query = QStringLiteral("query ChannelPointsBranding($channelName: String!) { channel(name: $channelName) { communityPointsSettings { name image { url url2x url4x } defaultImage { url url2x url4x } } } }");
    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("ChannelPointsBranding")},
        {QStringLiteral("variables"), QJsonObject{{QStringLiteral("channelName"), login}}},
        {QStringLiteral("query"), query}
    };

    requestGraphql(payload, [this, login, balance](const QJsonObject &response, const QString &) {
        const QJsonObject channel = response.value(QStringLiteral("data")).toObject().value(QStringLiteral("channel")).toObject();
        const QJsonObject settings = channel.value(QStringLiteral("communityPointsSettings")).toObject();
        const QJsonObject image = settings.value(QStringLiteral("image")).toObject().isEmpty()
            ? settings.value(QStringLiteral("defaultImage")).toObject()
            : settings.value(QStringLiteral("image")).toObject();
        QString icon = image.value(QStringLiteral("url2x")).toString();
        if (icon.isEmpty())
            icon = image.value(QStringLiteral("url")).toString();
        if (icon.isEmpty())
            icon = image.value(QStringLiteral("url4x")).toString();
        const QString pointsName = settings.value(QStringLiteral("name")).toString();
        emit channelPointsReady(login, balance, pointsName, icon);
    });
}

void TwitchApiClient::fetchAccountProfile()
{
    if (accessToken_.isEmpty()) {
        emit errorOccurred(QStringLiteral("Сначала подключи Twitch."));
        return;
    }

    requestJson(QUrl(QStringLiteral("https://api.twitch.tv/helix/users")), [this](const QJsonObject &payload, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Не удалось загрузить профиль Twitch: %1").arg(error));
            return;
        }
        const QJsonArray data = payload.value(QStringLiteral("data")).toArray();
        if (data.isEmpty()) {
            emit errorOccurred(QStringLiteral("Twitch не вернул профиль аккаунта."));
            return;
        }
        emit accountProfileReady(data.first().toObject());
    });
}

void TwitchApiClient::fetchFollowedChannels()
{
    if (accessToken_.isEmpty() || userId_.isEmpty()) {
        emit errorOccurred(QStringLiteral("Нет активной сессии Twitch."));
        return;
    }
    fetchFollowedPage(QString(), QJsonArray());
}

void TwitchApiClient::fetchFollowedPage(const QString &cursor, const QJsonArray &collected)
{
    QUrl url(QStringLiteral("https://api.twitch.tv/helix/channels/followed"));
    QUrlQuery query;
    query.addQueryItem(QStringLiteral("user_id"), userId_);
    query.addQueryItem(QStringLiteral("first"), QStringLiteral("100"));
    if (!cursor.isEmpty())
        query.addQueryItem(QStringLiteral("after"), cursor);
    url.setQuery(query);

    requestJson(url, [this, collected](const QJsonObject &payload, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Не удалось загрузить подписки Twitch: %1").arg(error));
            return;
        }

        QJsonArray all = collected;
        const QJsonArray page = payload.value(QStringLiteral("data")).toArray();
        for (const QJsonValue &value : page)
            all.append(value);

        const QString nextCursor = payload.value(QStringLiteral("pagination")).toObject().value(QStringLiteral("cursor")).toString();
        if (!nextCursor.isEmpty() && all.size() < 1000) {
            fetchFollowedPage(nextCursor, all);
            return;
        }
        fetchChannelDetails(all);
    });
}

void TwitchApiClient::fetchChannelDetails(const QJsonArray &followed)
{
    if (followed.isEmpty()) {
        emit followedChannelsReady(QJsonArray());
        return;
    }
    fetchProfileBatch(followed, 0, QJsonArray());
}

void TwitchApiClient::fetchProfileBatch(const QJsonArray &followed, int offset, const QJsonArray &profiles)
{
    if (offset >= followed.size()) {
        fetchStreamBatch(profiles, followed, 0, QJsonArray());
        return;
    }

    QUrl url(QStringLiteral("https://api.twitch.tv/helix/users"));
    QUrlQuery query;
    const int end = qMin(offset + 100, static_cast<int>(followed.size()));
    for (int index = offset; index < end; ++index) {
        const QString id = followed.at(index).toObject().value(QStringLiteral("broadcaster_id")).toString();
        if (!id.isEmpty())
            query.addQueryItem(QStringLiteral("id"), id);
    }
    url.setQuery(query);

    requestJson(url, [this, followed, offset, profiles](const QJsonObject &payload, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Не удалось загрузить профили каналов: %1").arg(error));
            return;
        }
        QJsonArray allProfiles = profiles;
        const QJsonArray page = payload.value(QStringLiteral("data")).toArray();
        for (const QJsonValue &value : page)
            allProfiles.append(value);
        fetchProfileBatch(followed, offset + 100, allProfiles);
    });
}

void TwitchApiClient::fetchStreamBatch(const QJsonArray &profiles, const QJsonArray &followed, int offset, const QJsonArray &streams)
{
    if (offset >= profiles.size()) {
        publishFollowedChannels(profiles, followed, streams);
        return;
    }

    QUrl url(QStringLiteral("https://api.twitch.tv/helix/streams"));
    QUrlQuery query;
    const int end = qMin(offset + 100, static_cast<int>(profiles.size()));
    for (int index = offset; index < end; ++index) {
        const QString id = profiles.at(index).toObject().value(QStringLiteral("id")).toString();
        if (!id.isEmpty())
            query.addQueryItem(QStringLiteral("user_id"), id);
    }
    url.setQuery(query);

    requestJson(url, [this, profiles, followed, offset, streams](const QJsonObject &payload, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Не удалось загрузить статусы каналов: %1").arg(error));
            return;
        }
        QJsonArray allStreams = streams;
        const QJsonArray page = payload.value(QStringLiteral("data")).toArray();
        for (const QJsonValue &value : page)
            allStreams.append(value);
        fetchStreamBatch(profiles, followed, offset + 100, allStreams);
    });
}

void TwitchApiClient::publishFollowedChannels(const QJsonArray &profiles, const QJsonArray &followed, const QJsonArray &streams)
{
    QHash<QString, QJsonObject> followedById;
    for (const QJsonValue &value : followed) {
        const QJsonObject item = value.toObject();
        followedById.insert(item.value(QStringLiteral("broadcaster_id")).toString(), item);
    }

    QHash<QString, QJsonObject> streamsById;
    for (const QJsonValue &value : streams) {
        const QJsonObject stream = value.toObject();
        streamsById.insert(stream.value(QStringLiteral("user_id")).toString(), stream);
    }

    QJsonArray result;
    for (const QJsonValue &value : profiles) {
        QJsonObject profile = value.toObject();
        const QString id = profile.value(QStringLiteral("id")).toString();
        const QJsonObject follow = followedById.value(id);
        const QJsonObject stream = streamsById.value(id);
        profile.insert(QStringLiteral("followed_at"), follow.value(QStringLiteral("followed_at")));
        profile.insert(QStringLiteral("is_live"), !stream.isEmpty());
        profile.insert(QStringLiteral("viewer_count"), stream.value(QStringLiteral("viewer_count")).toInt());
        profile.insert(QStringLiteral("game_name"), stream.value(QStringLiteral("game_name")).toString());
        profile.insert(QStringLiteral("stream_title"), stream.value(QStringLiteral("title")).toString());
        result.append(profile);
    }

    emit followedChannelsReady(result);
}
