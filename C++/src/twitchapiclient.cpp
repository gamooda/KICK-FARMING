#include "twitchapiclient.h"

#include <QHash>
#include <QJsonDocument>
#include <QSet>
#include <functional>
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


void TwitchApiClient::fetchDropsInventory()
{
    if (accessToken_.isEmpty())
        return;
    const auto parseCampaigns = [this](const QJsonObject &response, const QString &) {
        QJsonArray result;
        QSet<QString> seen;
        std::function<void(const QJsonValue &, int)> walk;
        walk = [&](const QJsonValue &value, int depth) {
            if (depth > 14)
                return;
            if (value.isArray()) {
                for (const QJsonValue &item : value.toArray())
                    walk(item, depth + 1);
                return;
            }
            if (!value.isObject())
                return;
            QJsonObject object = value.toObject();
            if (object.contains(QStringLiteral("node")) && object.value(QStringLiteral("node")).isObject())
                object = object.value(QStringLiteral("node")).toObject();
            if (object.contains(QStringLiteral("campaign")) && object.value(QStringLiteral("campaign")).isObject() && !object.contains(QStringLiteral("timeBasedDrops")))
                object = object.value(QStringLiteral("campaign")).toObject();
            const QJsonArray timeDrops = object.value(QStringLiteral("timeBasedDrops")).toArray();
            const QString id = object.value(QStringLiteral("id")).toString(object.value(QStringLiteral("campaignID")).toString());
            if (!timeDrops.isEmpty() && !id.isEmpty() && !seen.contains(id)) {
                seen.insert(id);
                const QJsonObject game = object.value(QStringLiteral("game")).toObject();
                QJsonArray rewards;
                for (const QJsonValue &dropValue : timeDrops) {
                    QJsonObject drop = dropValue.toObject();
                    const QJsonObject benefit = drop.value(QStringLiteral("benefit")).toObject();
                    const QJsonObject progress = drop.value(QStringLiteral("self")).toObject();
                    QString benefitName = benefit.value(QStringLiteral("name")).toString();
                    if (benefitName.isEmpty()) {
                        const QJsonArray benefitEdges = drop.value(QStringLiteral("benefitEdges")).toArray();
                        if (!benefitEdges.isEmpty())
                            benefitName = benefitEdges.first().toObject().value(QStringLiteral("benefit")).toObject().value(QStringLiteral("name")).toString();
                    }
                    const QString instanceId = progress.value(QStringLiteral("dropInstanceID")).toString(drop.value(QStringLiteral("dropInstanceID")).toString());
                    const int required = drop.value(QStringLiteral("requiredMinutesWatched")).toInt(progress.value(QStringLiteral("requiredMinutesWatched")).toInt(drop.value(QStringLiteral("requiredMinutes")).toInt()));
                    const int current = drop.value(QStringLiteral("currentMinutesWatched")).toInt(progress.value(QStringLiteral("currentMinutesWatched")).toInt(drop.value(QStringLiteral("currentMinutes")).toInt()));
                    const bool claimed = !drop.value(QStringLiteral("claimedAt")).toString().isEmpty() || !progress.value(QStringLiteral("claimedAt")).toString().isEmpty() || drop.value(QStringLiteral("isClaimed")).toBool() || progress.value(QStringLiteral("isClaimed")).toBool();
                    const bool preconditionsMet = progress.value(QStringLiteral("hasPreconditionsMet")).toBool(true);
                    rewards.append(QJsonObject{
                        {QStringLiteral("id"), drop.value(QStringLiteral("id")).toString()},
                        {QStringLiteral("name"), benefitName.isEmpty() ? drop.value(QStringLiteral("name")).toString(QStringLiteral("Награда")) : benefitName},
                        {QStringLiteral("requiredMinutes"), required},
                        {QStringLiteral("currentMinutes"), current},
                        {QStringLiteral("claimed"), claimed},
                        {QStringLiteral("claimable"), !claimed && preconditionsMet && !instanceId.isEmpty() && required > 0 && current >= required},
                        {QStringLiteral("dropInstanceID"), instanceId},
                        {QStringLiteral("image"), benefit.value(QStringLiteral("image")).toObject().value(QStringLiteral("url")).toString()}
                    });
                }
                result.append(QJsonObject{
                    {QStringLiteral("id"), id},
                    {QStringLiteral("name"), object.value(QStringLiteral("name")).toString(object.value(QStringLiteral("displayName")).toString(QStringLiteral("Twitch Drops")))},
                    {QStringLiteral("game"), game.value(QStringLiteral("name")).toString(object.value(QStringLiteral("gameName")).toString(QStringLiteral("Общая кампания")))},
                    {QStringLiteral("status"), object.value(QStringLiteral("status")).toString(object.value(QStringLiteral("campaignStatus")).toString())},
                    {QStringLiteral("rewards"), rewards}
                });
            }
            const QJsonObject nested = value.toObject();
            for (auto it = nested.begin(); it != nested.end(); ++it)
                if (it.value().isObject() || it.value().isArray())
                    walk(it.value(), depth + 1);
        };
        walk(response, 0);
        emit dropsInventoryReady(result);
    };
    const QJsonObject inventory{
        {QStringLiteral("operationName"), QStringLiteral("Inventory")},
        {QStringLiteral("variables"), QJsonObject{{QStringLiteral("fetchRewardCampaigns"), true}}},
        {QStringLiteral("extensions"), QJsonObject{{QStringLiteral("persistedQuery"), QJsonObject{{QStringLiteral("version"), 1}, {QStringLiteral("sha256Hash"), QStringLiteral("d86775d0ef16a63a33ad52e80eaff963b2d5b72fada7c991504a57496e1d8e4b")}}}}}
    };
    const QJsonObject dashboard{
        {QStringLiteral("operationName"), QStringLiteral("ViewerDropsDashboard")},
        {QStringLiteral("variables"), QJsonObject{{QStringLiteral("fetchRewardCampaigns"), true}}},
        {QStringLiteral("extensions"), QJsonObject{{QStringLiteral("persistedQuery"), QJsonObject{{QStringLiteral("version"), 1}, {QStringLiteral("sha256Hash"), QStringLiteral("5a4da2ab3d5b47c9f9ce864e727b2cb346af1e3ea8b897fe8f704a97ff017619")}}}}}
    };
    requestGraphql(inventory, [this, dashboard, parseCampaigns](const QJsonObject &response, const QString &error) {
        if (!error.isEmpty()) {
            emit errorOccurred(QStringLiteral("Twitch Drops Inventory: %1").arg(error));
            return;
        }
        parseCampaigns(response, QString());
        requestGraphql(dashboard, [parseCampaigns](const QJsonObject &dashboardResponse, const QString &dashboardError) {
            if (!dashboardError.isEmpty())
                return;
            parseCampaigns(dashboardResponse, QString());
        });
    });
}


void TwitchApiClient::claimDrop(const QString &dropInstanceId)
{
    if (dropInstanceId.isEmpty() || accessToken_.isEmpty())
        return;
    emit activityLog(QStringLiteral("INFO"), QStringLiteral("Запрошено получение Twitch Drop · %1").arg(dropInstanceId));
    const QJsonObject payload{
        {QStringLiteral("operationName"), QStringLiteral("DropsPage_ClaimDropRewards")},
        {QStringLiteral("variables"), QJsonObject{{QStringLiteral("input"), QJsonObject{{QStringLiteral("dropInstanceID"), dropInstanceId}}}}},
        {QStringLiteral("extensions"), QJsonObject{{QStringLiteral("persistedQuery"), QJsonObject{{QStringLiteral("version"), 1}, {QStringLiteral("sha256Hash"), QStringLiteral("a455deea71bdc9015b78eb49f4acfbce8baa7ccbedd28e549bb025bd0f751930")}}}}}
    };
    requestGraphql(payload, [this, dropInstanceId](const QJsonObject &response, const QString &error) {
        const QJsonObject data = response.value(QStringLiteral("data")).toObject();
        const QJsonObject claim = data.value(QStringLiteral("claimDropRewards")).toObject();
        const QString status = claim.value(QStringLiteral("status")).toString();
        const bool success = error.isEmpty() && (status == QStringLiteral("ELIGIBLE_FOR_ALL") || status == QStringLiteral("DROP_INSTANCE_ALREADY_CLAIMED"));
        emit dropClaimResult(dropInstanceId, success);
        if (success) {
            emit activityLog(QStringLiteral("SUCCESS"), QStringLiteral("Twitch Drop получен · %1").arg(dropInstanceId));
        } else {
            const QString reason = error.isEmpty() ? status : error;
            emit activityLog(QStringLiteral("ERROR"), QStringLiteral("Не удалось получить Twitch Drop · %1 · %2").arg(dropInstanceId, reason));
            emit errorOccurred(QStringLiteral("Не удалось получить Twitch Drop: %1").arg(reason));
        }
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
            claimChannelBonus(login, channelId, claimId);

        fetchChannelPointsBranding(login, balance);
    });
}

void TwitchApiClient::claimChannelBonus(const QString &login, const QString &channelId, const QString &claimId)
{
    emit activityLog(QStringLiteral("INFO"), QStringLiteral("Обнаружен доступный бонус Channel Points · @%1").arg(login));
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

    requestGraphql(payload, [this, login](const QJsonObject &, const QString &error) {
        if (error.isEmpty()) {
            emit activityLog(QStringLiteral("SUCCESS"), QStringLiteral("Запрос на получение бонуса Channel Points принят · @%1").arg(login));
        } else {
            emit activityLog(QStringLiteral("ERROR"), QStringLiteral("Ошибка получения бонуса Channel Points · @%1 · %2").arg(login, error));
            emit errorOccurred(QStringLiteral("Не удалось забрать бонус Channel Points: %1").arg(error));
        }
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
