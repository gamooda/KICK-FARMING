#include "twitchauth.h"
#include "credentialstore.h"
#include "applogger.h"

#include <QDateTime>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkRequest>
#include <QUrl>
#include <QUrlQuery>
#include <QUuid>

namespace {
const QString clientId = QStringLiteral("ue6666qo983tsx6so1t0vnawi233wa");
const QString userAgent = QStringLiteral("Mozilla/5.0 (Linux; Android 7.1; Smart Box C1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36");
const QString scopes = QStringLiteral("channel_read chat:read user_blocks_edit user_blocks_read user_follows_edit user_read user:read:follows");
}

TwitchAuthManager::TwitchAuthManager(QObject *parent)
    : QObject(parent)
{
    pollTimer_.setSingleShot(false);
    expiryTimer_.setSingleShot(true);
    deviceId_ = QUuid::createUuid().toString(QUuid::Id128);
    connect(&pollTimer_, &QTimer::timeout, this, &TwitchAuthManager::pollDeviceToken);
    connect(&expiryTimer_, &QTimer::timeout, this, [this] {
        if (!authenticated_ && !cancelled_ && !deviceCode_.isEmpty())
            finishFailure(QStringLiteral("Срок действия кода Twitch истёк. Запусти подключение заново."));
    });
}

void TwitchAuthManager::startLogin()
{
    cancel();
    expiryTimer_.stop();
    cancelled_ = false;
    restorePending_ = false;
    authenticated_ = false;
    accessToken_.clear();
    refreshToken_.clear();
    username_.clear();
    userId_.clear();
    deviceCode_.clear();
    userCode_.clear();
    verificationUrl_.clear();
    pollInterval_ = 5;
    AppLogger::write(QStringLiteral("INFO"), QStringLiteral("Twitch device login started."));
    emit statusChanged(QStringLiteral("Запрашиваю код подтверждения Twitch…"));
    requestDeviceCode();
}

void TwitchAuthManager::cancel()
{
    cancelled_ = true;
    pollTimer_.stop();
    expiryTimer_.stop();
    if (activeReply_) {
        QNetworkReply *reply = activeReply_.data();
        activeReply_.clear();
        reply->disconnect(this);
        reply->abort();
        reply->deleteLater();
    }
}

bool TwitchAuthManager::restoreSession()
{
    const QJsonObject credentials = CredentialStore::load();
    accessToken_ = credentials.value(QStringLiteral("access_token")).toString();
    refreshToken_ = credentials.value(QStringLiteral("refresh_token")).toString();
    username_ = credentials.value(QStringLiteral("username")).toString();
    userId_ = credentials.value(QStringLiteral("user_id")).toString();
    if (accessToken_.isEmpty())
        return false;

    cancelled_ = false;
    restorePending_ = true;
    AppLogger::write(QStringLiteral("INFO"), QStringLiteral("Restoring saved Twitch session."));
    emit statusChanged(QStringLiteral("Проверяю сохранённую сессию Twitch…"));
    validateAccessToken(accessToken_);
    return true;
}

void TwitchAuthManager::logout()
{
    cancel();
    CredentialStore::clear();
    authenticated_ = false;
    restorePending_ = false;
    accessToken_.clear();
    refreshToken_.clear();
    username_.clear();
    userId_.clear();
    emit statusChanged(QStringLiteral("Аккаунт Twitch отключён."));
}

bool TwitchAuthManager::isAuthenticated() const
{
    return authenticated_;
}

QString TwitchAuthManager::username() const
{
    return username_;
}

QString TwitchAuthManager::userId() const
{
    return userId_;
}

QString TwitchAuthManager::accessToken() const
{
    return accessToken_;
}

void TwitchAuthManager::requestDeviceCode()
{
    QNetworkRequest request(QUrl(QStringLiteral("https://id.twitch.tv/oauth2/device")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/x-www-form-urlencoded"));
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    request.setRawHeader("X-Device-Id", deviceId_.toUtf8());
    request.setRawHeader("Origin", "https://android.tv.twitch.tv");
    request.setRawHeader("Referer", "https://android.tv.twitch.tv/");

    QUrlQuery form;
    form.addQueryItem(QStringLiteral("client_id"), clientId);
    form.addQueryItem(QStringLiteral("scopes"), scopes);

    QNetworkReply *reply = network_.post(request, form.query(QUrl::FullyEncoded).toUtf8());
    activeReply_ = reply;

    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        clearReply(reply);
        if (cancelled_) {
            reply->deleteLater();
            return;
        }

        const QByteArray body = reply->readAll();
        const QJsonObject payload = QJsonDocument::fromJson(body).object();

        if (reply->error() != QNetworkReply::NoError) {
            finishFailure(QStringLiteral("Не удалось запросить код Twitch: %1").arg(reply->errorString()));
            reply->deleteLater();
            return;
        }

        deviceCode_ = payload.value(QStringLiteral("device_code")).toString();
        userCode_ = payload.value(QStringLiteral("user_code")).toString();
        verificationUrl_ = payload.value(QStringLiteral("verification_uri")).toString(QStringLiteral("https://www.twitch.tv/activate"));
        pollInterval_ = qMax(1, payload.value(QStringLiteral("interval")).toInt(5));
        const int expiresIn = payload.value(QStringLiteral("expires_in")).toInt(1800);

        if (deviceCode_.isEmpty() || userCode_.isEmpty()) {
            finishFailure(QStringLiteral("Twitch не вернул код подтверждения."));
            reply->deleteLater();
            return;
        }

        emit deviceCodeReady(userCode_, verificationUrl_);
        emit statusChanged(QStringLiteral("Ожидаю подтверждения кода в Twitch."));
        pollTimer_.start(pollInterval_ * 1000);
        expiryTimer_.start(expiresIn * 1000);
        reply->deleteLater();
    });
}

void TwitchAuthManager::pollDeviceToken()
{
    if (cancelled_ || deviceCode_.isEmpty() || activeReply_)
        return;

    QNetworkRequest request(QUrl(QStringLiteral("https://id.twitch.tv/oauth2/token")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/x-www-form-urlencoded"));
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("User-Agent", userAgent.toUtf8());
    request.setRawHeader("X-Device-Id", deviceId_.toUtf8());
    request.setRawHeader("Origin", "https://android.tv.twitch.tv");
    request.setRawHeader("Referer", "https://android.tv.twitch.tv/");

    QUrlQuery form;
    form.addQueryItem(QStringLiteral("client_id"), clientId);
    form.addQueryItem(QStringLiteral("device_code"), deviceCode_);
    form.addQueryItem(QStringLiteral("grant_type"), QStringLiteral("urn:ietf:params:oauth:grant-type:device_code"));

    QNetworkReply *reply = network_.post(request, form.query(QUrl::FullyEncoded).toUtf8());
    activeReply_ = reply;

    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        clearReply(reply);
        if (cancelled_) {
            reply->deleteLater();
            return;
        }

        const QByteArray body = reply->readAll();
        const QJsonObject payload = QJsonDocument::fromJson(body).object();
        const QString error = payload.value(QStringLiteral("message")).toString(payload.value(QStringLiteral("error")).toString());

        if (reply->error() != QNetworkReply::NoError) {
            if (error == QStringLiteral("authorization_pending")) {
                reply->deleteLater();
                return;
            }
            if (error == QStringLiteral("slow_down")) {
                pollInterval_ += 5;
                pollTimer_.start(pollInterval_ * 1000);
                reply->deleteLater();
                return;
            }
            if (error == QStringLiteral("expired_token") || error == QStringLiteral("invalid device code")) {
                finishFailure(QStringLiteral("Код Twitch истёк. Запусти подключение заново."));
                reply->deleteLater();
                return;
            }
            if (error == QStringLiteral("access_denied")) {
                finishFailure(QStringLiteral("Вход в Twitch был отклонён."));
                reply->deleteLater();
                return;
            }
            reply->deleteLater();
            finishFailure(QStringLiteral("Ошибка проверки кода Twitch: %1").arg(error.isEmpty() ? reply->errorString() : error));
            return;
        }

        const QString token = payload.value(QStringLiteral("access_token")).toString();
        if (token.isEmpty()) {
            reply->deleteLater();
            finishFailure(QStringLiteral("Twitch вернул ответ без токена доступа."));
            return;
        }

        accessToken_ = token;
        refreshToken_ = payload.value(QStringLiteral("refresh_token")).toString();
        pollTimer_.stop();
        emit statusChanged(QStringLiteral("Код подтверждён. Проверяю аккаунт…"));
        reply->deleteLater();
        validateAccessToken(token);
    });
}

void TwitchAuthManager::validateAccessToken(const QString &token)
{
    QNetworkRequest request(QUrl(QStringLiteral("https://id.twitch.tv/oauth2/validate")));
    request.setRawHeader("Authorization", QByteArray("OAuth ") + token.toUtf8());
    request.setRawHeader("User-Agent", userAgent.toUtf8());

    QNetworkReply *reply = network_.get(request);
    activeReply_ = reply;

    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        clearReply(reply);
        if (cancelled_) {
            reply->deleteLater();
            return;
        }

        const QByteArray body = reply->readAll();
        const QJsonObject payload = QJsonDocument::fromJson(body).object();

        if (reply->error() != QNetworkReply::NoError) {
            const QString message = QStringLiteral("Twitch не подтвердил токен: %1").arg(reply->errorString());
            reply->deleteLater();
            if (restorePending_ && !refreshToken_.isEmpty()) {
                refreshAccessToken();
                return;
            }
            finishFailure(message);
            return;
        }

        username_ = payload.value(QStringLiteral("login")).toString();
        userId_ = payload.value(QStringLiteral("user_id")).toString();
        if (username_.isEmpty() || userId_.isEmpty()) {
            reply->deleteLater();
            finishFailure(QStringLiteral("Twitch выдал токен, но не вернул данные аккаунта."));
            return;
        }

        authenticated_ = true;
        restorePending_ = false;
        expiryTimer_.stop();
        deviceCode_.clear();
        CredentialStore::save({
            {QStringLiteral("access_token"), accessToken_},
            {QStringLiteral("refresh_token"), refreshToken_},
            {QStringLiteral("username"), username_},
            {QStringLiteral("user_id"), userId_}
        });
        reply->deleteLater();
        AppLogger::write(QStringLiteral("INFO"), QStringLiteral("Twitch account authenticated: %1").arg(username_));
        emit statusChanged(QStringLiteral("Аккаунт Twitch подключён."));
        emit authenticated(username_, userId_);
    });
}

void TwitchAuthManager::refreshAccessToken()
{
    if (refreshToken_.isEmpty()) {
        finishFailure(QStringLiteral("Сохранённая сессия Twitch истекла. Подключи аккаунт заново."));
        return;
    }

    QNetworkRequest request(QUrl(QStringLiteral("https://id.twitch.tv/oauth2/token")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/x-www-form-urlencoded"));
    request.setRawHeader("Client-ID", clientId.toUtf8());
    request.setRawHeader("User-Agent", userAgent.toUtf8());

    QUrlQuery form;
    form.addQueryItem(QStringLiteral("client_id"), clientId);
    form.addQueryItem(QStringLiteral("grant_type"), QStringLiteral("refresh_token"));
    form.addQueryItem(QStringLiteral("refresh_token"), refreshToken_);

    QNetworkReply *reply = network_.post(request, form.query(QUrl::FullyEncoded).toUtf8());
    activeReply_ = reply;

    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        clearReply(reply);
        if (cancelled_) {
            reply->deleteLater();
            return;
        }

        const QByteArray body = reply->readAll();
        const QJsonObject payload = QJsonDocument::fromJson(body).object();
        if (reply->error() != QNetworkReply::NoError || payload.value(QStringLiteral("access_token")).toString().isEmpty()) {
            const QString message = payload.value(QStringLiteral("message")).toString(reply->errorString());
            reply->deleteLater();
            finishFailure(QStringLiteral("Не удалось обновить сессию Twitch: %1").arg(message));
            return;
        }

        accessToken_ = payload.value(QStringLiteral("access_token")).toString();
        refreshToken_ = payload.value(QStringLiteral("refresh_token")).toString(refreshToken_);
        reply->deleteLater();
        validateAccessToken(accessToken_);
    });
}

void TwitchAuthManager::finishFailure(const QString &message)
{
    pollTimer_.stop();
    expiryTimer_.stop();
    cancelled_ = true;
    restorePending_ = false;
    deviceCode_.clear();
    if (activeReply_) {
        QNetworkReply *reply = activeReply_.data();
        activeReply_.clear();
        reply->disconnect(this);
        reply->abort();
        reply->deleteLater();
    }
    AppLogger::write(QStringLiteral("ERROR"), message);
    emit statusChanged(message);
    emit failed(message);
}

void TwitchAuthManager::clearReply(QNetworkReply *reply)
{
    if (activeReply_ == reply)
        activeReply_.clear();
}
