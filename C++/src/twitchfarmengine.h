#pragma once

#include <QHash>
#include <QJsonArray>
#include <QJsonObject>
#include <QNetworkAccessManager>
#include <QNetworkRequest>
#include <QUrl>
#include <QObject>
#include <QSet>
#include <QStringList>
#include <functional>
#include <QTimer>
#include <QWebSocket>

struct TwitchFarmStream
{
    QString login;
    QString userId;
    QString broadcastId;
    QString gameId;
    QString gameName;
    QString title;
    int viewerCount = 0;
    QUrl hlsUrl;
    QString spadeUrl;
    QSet<QString> watchedSegments;
    QStringList watchedSegmentOrder;
    qint64 lastMinuteSent = 0;
    qint64 lastSegmentAt = 0;
    qint64 lastSpadeAttempt = 0;
    bool playbackLoading = false;
    bool playlistLoading = false;
    bool spadeLoading = false;
};

class TwitchFarmEngine final : public QObject
{
    Q_OBJECT

public:
    explicit TwitchFarmEngine(QObject *parent = nullptr);

    void setCredentials(const QString &accessToken, const QString &userId);
    void setChannels(const QStringList &channels);
    void setPredictionSettings(const QJsonObject &settings, bool enabled);
    void setChannelPoints(const QString &login, int balance);
    void start();
    void stop();
    bool isRunning() const;
    QStringList onlineChannels() const;

signals:
    void statusChanged(const QString &status);
    void activeSlotsChanged(const QJsonArray &slotData);
    void logMessage(const QString &message);
    void channelPointsChanged(const QString &login, int balance);

private:
    void refreshStreams();
    void pollPredictions();
    void handlePredictionEvent(const QString &login, const QJsonObject &event);
    void schedulePrediction(const QString &login, const QString &eventId, const QJsonObject &event);
    void refreshPredictionBeforeBet(const QString &login, const QString &eventId);
    void placePrediction(const QString &login, const QJsonObject &event);
    void cancelPendingPredictions();
    void chooseSlots(bool rotate);
    void watchActiveSlots();
    void requestPlaybackToken(const QString &login);
    void fetchMasterPlaylist(const QString &login, const QString &signature, const QString &token);
    void fetchMediaPlaylist(const QString &login, const QUrl &url);
    void markPlaylistSegments(const QString &login, const QUrl &baseUrl, const QStringList &segments);
    void ensureSpadeUrl(const QString &login);
    void sendMinuteWatched();
    void sendSpadeEvent(const QString &login);
    void connectEventSub();
    void subscribeRaidEvents();
    void subscribeRaidEvent(const QString &login, const QString &broadcasterId);
    void handleEventSubMessage(const QString &message);
    void requestGraphql(const QJsonObject &payload, std::function<void(const QJsonObject &, const QString &)> callback);
    void publishSlots();
    QStringList parseMasterPlaylist(const QString &text, const QUrl &baseUrl) const;
    QStringList parseMediaPlaylist(const QString &text, const QUrl &baseUrl) const;
    QNetworkRequest makeHelixRequest(const QUrl &url) const;

    QNetworkAccessManager network_;
    QTimer pollTimer_;
    QTimer minuteTimer_;
    QTimer rotationTimer_;
    QTimer predictionTimer_;
    QTimer eventSubReconnectTimer_;
    QWebSocket eventSubSocket_;
    QString eventSubReconnectUrl_;
    QString eventSubSessionId_;
    QSet<QString> eventSubSubscribedChannels_;
    QSet<QString> handledRaidIds_;
    bool eventSubSessionTransferPending_ = false;
    QString accessToken_;
    QString userId_;
    QString deviceId_;
    QString clientSessionId_;
    QStringList configuredChannels_;
    QStringList onlineChannels_;
    QStringList activeSlots_;
    QHash<QString, TwitchFarmStream> streams_;
    QHash<QString, int> channelPoints_;
    QHash<QString, QJsonObject> pendingPredictionEvents_;
    QHash<QString, QTimer *> predictionTimers_;
    QSet<QString> predictionRequests_;
    QSet<QString> predictionBetChecks_;
    QSet<QString> handledPredictionIds_;
    QJsonObject predictionSettings_;
    int rotationCursor_ = 0;
    bool running_ = false;
    bool streamsLoading_ = false;
    bool predictionsEnabled_ = true;
    int predictionGeneration_ = 0;
};
