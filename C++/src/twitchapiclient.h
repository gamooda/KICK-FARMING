#pragma once

#include <QJsonArray>
#include <QJsonObject>
#include <QNetworkAccessManager>
#include <QNetworkRequest>
#include <QUrl>
#include <QObject>
#include <QString>
#include <functional>

class TwitchApiClient final : public QObject
{
    Q_OBJECT

public:
    explicit TwitchApiClient(QObject *parent = nullptr);

    void setCredentials(const QString &accessToken, const QString &userId);
    void fetchAccountProfile();
    void fetchFollowedChannels();
    void fetchChannelPoints(const QString &channelLogin);
    void fetchDropsInventory();
    void claimDrop(const QString &dropInstanceId);

signals:
    void accountProfileReady(const QJsonObject &profile);
    void dropsInventoryReady(const QJsonArray &drops);
    void dropClaimResult(const QString &dropInstanceId, bool success);
    void followedChannelsReady(const QJsonArray &channels);
    void channelPointsReady(const QString &login, int balance, const QString &pointsName, const QString &iconUrl);
    void errorOccurred(const QString &message);
    void activityLog(const QString &level, const QString &message);

private:
    using JsonCallback = std::function<void(const QJsonObject &, const QString &)>;

    void requestJson(const QUrl &url, JsonCallback callback);
    void fetchFollowedPage(const QString &cursor, const QJsonArray &collected);
    void requestGraphql(const QJsonObject &payload, JsonCallback callback);
    void claimChannelBonus(const QString &login, const QString &channelId, const QString &claimId);
    void fetchChannelPointsBranding(const QString &login, int balance);
    void fetchChannelDetails(const QJsonArray &followed);
    void fetchProfileBatch(const QJsonArray &followed, int offset, const QJsonArray &profiles);
    void fetchStreamBatch(const QJsonArray &profiles, const QJsonArray &followed, int offset, const QJsonArray &streams);
    void publishFollowedChannels(const QJsonArray &profiles, const QJsonArray &followed, const QJsonArray &streams);

    QNetworkRequest makeRequest(const QUrl &url) const;

    QNetworkAccessManager network_;
    QString accessToken_;
    QString userId_;
    QString deviceId_;
    QString clientSessionId_;
};
