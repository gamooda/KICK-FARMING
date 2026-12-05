#pragma once

#include <QMainWindow>
#include <QHash>
#include <QJsonArray>
#include <QElapsedTimer>
#include <QPixmap>
#include <QPointer>
#include <QList>
#include "appconfig.h"
#include <QString>

class QLabel;
class QFrame;
class QResizeEvent;
class QShowEvent;
class QEvent;
class QListWidget;
class QStackedWidget;
class QTimer;
class QPushButton;
class QLineEdit;
class QGridLayout;
class QScrollArea;
class QNetworkAccessManager;
class QSlider;
class QComboBox;
class QCheckBox;
class QProgressBar;
class QUrl;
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
    void changeEvent(QEvent *event) override;
    void showEvent(QShowEvent *event) override;
    void scheduleFollowersLayout();
    bool eventFilter(QObject *watched, QEvent *event) override;
    void showWelcomeOverlay(const QString &message = QString());
    void applyTheme();
    void refreshChannelList();
    void renderFollowers(const QJsonArray &channels);
    void refreshSettingsControls();
    void saveSettingsControls();
    void loadAvatar(QLabel *target, const QString &url, int size);
    void checkForUpdates();
    void downloadUpdate(const QUrl &url, const QString &tag);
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
    bool startupActivationDone_ = false;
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
    QWidget *followersWrap_ = nullptr;
    QGridLayout *followersGrid_ = nullptr;
    QScrollArea *followersScroll_ = nullptr;
    QLineEdit *followersInput_ = nullptr;
    QLabel *followersCount_ = nullptr;
    QNetworkAccessManager *imageNetwork_ = nullptr;
    QNetworkAccessManager *updateNetwork_ = nullptr;
    QHash<QString, QPixmap> avatarSourceCache_;
    QHash<QString, QList<QPointer<QLabel>>> avatarTargets_;
    QHash<QString, bool> avatarRequests_;
    QLabel *updateStatus_ = nullptr;
    QProgressBar *updateProgress_ = nullptr;
    QPushButton *updateButton_ = nullptr;
    QString updateDownloadUrl_;
    QString updateTag_;
    QLabel *accountAvatarLabel_ = nullptr;
    QLabel *settingsTwitchAvatar_ = nullptr;
    QLabel *settingsTwitchName_ = nullptr;
    QLabel *settingsTwitchStatus_ = nullptr;
    QLineEdit *settingsTwitchLogin_ = nullptr;
    QPushButton *settingsConnectTwitch_ = nullptr;
    QPushButton *settingsLogoutTwitch_ = nullptr;
    QLabel *topPointsLabel_ = nullptr;
    QLabel *topSessionLabel_ = nullptr;
    QElapsedTimer sessionClock_;
    QTimer *sessionUiTimer_ = nullptr;
    QListWidget *followersList_ = nullptr;
    QLabel *followersStatus_ = nullptr;
    QPushButton *refreshFollowersButton_ = nullptr;
    QPushButton *addFollowerButton_ = nullptr;
    QHash<QString, QString> channelPointsText_;
    QHash<QString, int> channelPointBalances_;
    QHash<QString, QCheckBox *> optionSwitches_;
    QHash<QString, QCheckBox *> appSwitches_;
    QComboBox *languageCombo_ = nullptr;
    QCheckBox *soundSwitch_ = nullptr;
    QSlider *volumeSlider_ = nullptr;
};
