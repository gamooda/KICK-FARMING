#pragma once

#include <QObject>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QPointer>
#include <QTimer>
#include <QString>

class TwitchAuthManager final : public QObject
{
    Q_OBJECT

public:
    explicit TwitchAuthManager(QObject *parent = nullptr);

    void startLogin();
    bool restoreSession();
    void logout();
    void cancel();

    bool isAuthenticated() const;
    QString username() const;
    QString userId() const;
    QString accessToken() const;

signals:
    void statusChanged(const QString &status);
    void deviceCodeReady(const QString &code, const QString &verificationUrl);
    void authenticated(const QString &username, const QString &userId);
    void failed(const QString &message);

private:
    void requestDeviceCode();
    void pollDeviceToken();
    void validateAccessToken(const QString &token);
    void refreshAccessToken();
    void finishFailure(const QString &message);
    void clearReply(QNetworkReply *reply);

    QNetworkAccessManager network_;
    QTimer pollTimer_;
    QTimer expiryTimer_;
    QPointer<QNetworkReply> activeReply_;
    QString deviceCode_;
    QString deviceId_;
    QString userCode_;
    QString verificationUrl_;
    QString accessToken_;
    QString refreshToken_;
    QString username_;
    QString userId_;
    int pollInterval_ = 5;
    bool authenticated_ = false;
    bool cancelled_ = false;
    bool restorePending_ = false;
};
