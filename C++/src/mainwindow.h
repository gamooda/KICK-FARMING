#pragma once

#include <QMainWindow>
#include <QHash>
#include "appconfig.h"
#include <QString>

class QLabel;
class QFrame;
class QResizeEvent;
class QListWidget;
class QStackedWidget;
class QTimer;
class QPushButton;
class QLineEdit;
class TwitchAuthManager;
class TwitchApiClient;
class TwitchFarmEngine;

class MainWindow final : public QMainWindow
{
    Q_OBJECT

public:
    explicit MainWindow(QWidget *parent = nullptr);

private:
    void buildInterface();
    void buildAuthOverlays();
    void resizeEvent(QResizeEvent *event) override;
    void showWelcomeOverlay(const QString &message = QString());
    void applyTheme();
    void refreshChannelList();
    QWidget *createPage(const QString &title, const QString &description);

    QListWidget *navigation_ = nullptr;
    QFrame *initializationOverlay_ = nullptr;
    QFrame *welcomeOverlay_ = nullptr;
    QLabel *initializationText_ = nullptr;
    QLabel *welcomeStatus_ = nullptr;
    QLabel *welcomeCode_ = nullptr;
    QPushButton *welcomeLoginButton_ = nullptr;
    QLabel *accountNameLabel_ = nullptr;
    QStackedWidget *pages_ = nullptr;
    QLabel *status_ = nullptr;
    QTimer *animationTimer_ = nullptr;
    int animationFrame_ = 0;
    TwitchAuthManager *twitchAuth_ = nullptr;
    QLabel *authStatus_ = nullptr;
    QLabel *authCode_ = nullptr;
    QPushButton *authButton_ = nullptr;
    QPushButton *browserButton_ = nullptr;
    QPushButton *logoutButton_ = nullptr;
    QString verificationUrl_;
    AppConfig config_;
    QListWidget *channelList_ = nullptr;
    QLineEdit *channelInput_ = nullptr;
    QLabel *channelStatus_ = nullptr;
    QPushButton *addChannelButton_ = nullptr;
    QPushButton *removeChannelButton_ = nullptr;
    TwitchApiClient *twitchApi_ = nullptr;
    TwitchFarmEngine *farmEngine_ = nullptr;
    QPushButton *farmToggleButton_ = nullptr;
    QLabel *farmStatus_ = nullptr;
    QLabel *farmSlots_ = nullptr;
    QListWidget *followersList_ = nullptr;
    QLabel *followersStatus_ = nullptr;
    QPushButton *refreshFollowersButton_ = nullptr;
    QPushButton *addFollowerButton_ = nullptr;
    QHash<QString, QString> channelPointsText_;
};
