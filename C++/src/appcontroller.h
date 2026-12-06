#pragma once

#include <QObject>
#include <QJsonObject>
#include <QJsonArray>
#include <QStringList>
#include <QElapsedTimer>
#include <QTimer>
#include <QSet>
#include "appconfig.h"

class TwitchAuthManager;
class TwitchApiClient;
class TwitchFarmEngine;

class TwitchApplicationController final : public QObject
{
    Q_OBJECT

public:
    explicit TwitchApplicationController(QObject *parent = nullptr);
    QJsonObject state() const;
    void handleMessage(const QJsonObject &message);
    void appendExternalLog(const QString &level, const QString &message);

signals:
    void stateChanged(const QJsonObject &state);
    void notificationRaised(const QString &message);
    void openExternalUrl(const QString &url);

private:
    void publish();
    void notify(const QString &message);
    void startLogin();
    void toggleFarm();
    void addChannel(const QString &channel);
    void removeChannel(const QString &channel);
    void refreshFollowers();
    void appendRecentLog(const QString &message);

    AppConfig config_;
    TwitchAuthManager *auth_ = nullptr;
    TwitchApiClient *api_ = nullptr;
    TwitchFarmEngine *farm_ = nullptr;
    QJsonObject profile_;
    QJsonArray followers_;
    QJsonArray drops_;
    QString status_ = QStringLiteral("Инициализация");
    QString farmStatus_ = QStringLiteral("Фарм не запущен");
    QJsonArray slots_;
    QString lastError_;
    QString deviceCode_;
    QString verificationUrl_;
    QJsonObject points_;
    QElapsedTimer sessionClock_;
    QSet<QString> dropClaimsInFlight_;
    QJsonArray recentRewards_;
    QJsonArray logs_;
    QTimer pointsRefreshTimer_;
};