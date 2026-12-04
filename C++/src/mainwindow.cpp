#include "mainwindow.h"
#include "twitchauth.h"
#include "twitchapiclient.h"
#include "twitchfarmengine.h"
#include "applogger.h"
#include "iconfactory.h"

#include <QFrame>
#include <QFile>
#include <QTextStream>
#include <QFileInfo>
#include <QDesktopServices>
#include <QJsonArray>
#include <QJsonObject>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QListWidgetItem>
#include <QPainter>
#include <QPushButton>
#include <QUrl>
#include <QVector>
#include <algorithm>
#include <QStackedWidget>
#include <QStringList>
#include <QTimer>
#include <QVBoxLayout>
#include <QWidget>
#include <QProgressBar>
#include <QResizeEvent>

namespace {
const QStringList pageNames{
    QStringLiteral("Каналы"),
    QStringLiteral("Инвентарь Drops"),
    QStringLiteral("Фолловеры"),
    QStringLiteral("Настройки"),
    QStringLiteral("Настройки прогнозов"),
    QStringLiteral("События и журнал"),
    QStringLiteral("О проекте")
};
}

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
{
    setWindowTitle(QStringLiteral("Twitch Farming"));
    resize(1180, 760);
    setMinimumSize(920, 620);
    config_.load();
    twitchAuth_ = new TwitchAuthManager(this);
    twitchApi_ = new TwitchApiClient(this);
    farmEngine_ = new TwitchFarmEngine(this);
    connect(twitchAuth_, &TwitchAuthManager::statusChanged, this, [this](const QString &status) {
        if (authStatus_)
            authStatus_->setText(status);
        if (initializationText_ && initializationOverlay_ && initializationOverlay_->isVisible())
            initializationText_->setText(status);
        if (welcomeStatus_ && welcomeOverlay_ && welcomeOverlay_->isVisible())
            welcomeStatus_->setText(status);
    });
    connect(twitchAuth_, &TwitchAuthManager::deviceCodeReady, this, [this](const QString &code, const QString &url) {
        verificationUrl_ = url;
        if (authCode_)
            authCode_->setText(code);
        if (welcomeCode_)
            welcomeCode_->setText(code);
        if (browserButton_)
            browserButton_->setEnabled(true);
        if (welcomeStatus_)
            welcomeStatus_->setText(QStringLiteral("Открой Twitch и подтверди вход. Приложение дождётся подтверждения автоматически."));
        QDesktopServices::openUrl(QUrl(verificationUrl_));
    });
    connect(twitchAuth_, &TwitchAuthManager::authenticated, this, [this](const QString &username, const QString &userId) {
        twitchApi_->setCredentials(twitchAuth_->accessToken(), userId);
        farmEngine_->setCredentials(twitchAuth_->accessToken(), userId);
        twitchApi_->fetchAccountProfile();
        twitchApi_->fetchFollowedChannels();
        for (const QString &channel : config_.channels()) {
            if (!channel.startsWith(QStringLiteral("kick:")))
                twitchApi_->fetchChannelPoints(channel);
        }
        if (authStatus_)
            authStatus_->setText(QStringLiteral("Подключён Twitch · %1").arg(username));
        if (accountNameLabel_)
            accountNameLabel_->setText(username);
        if (initializationOverlay_)
            initializationOverlay_->hide();
        if (welcomeOverlay_)
            welcomeOverlay_->hide();
        if (welcomeLoginButton_) {
            welcomeLoginButton_->setEnabled(true);
            welcomeLoginButton_->setText(QStringLiteral("Войти через Twitch"));
        }
        if (authButton_) {
            authButton_->setText(QStringLiteral("Переподключить Twitch"));
            authButton_->setEnabled(true);
        }
        if (authCode_)
            authCode_->setText(QStringLiteral("Аккаунт подтверждён"));
        if (logoutButton_)
            logoutButton_->setEnabled(true);
        if (farmToggleButton_)
            farmToggleButton_->setEnabled(true);
    });
    connect(twitchApi_, &TwitchApiClient::accountProfileReady, this, [this](const QJsonObject &profile) {
        if (authStatus_)
            authStatus_->setText(QStringLiteral("Подключён Twitch · %1").arg(profile.value(QStringLiteral("display_name")).toString(profile.value(QStringLiteral("login")).toString())));
    });
    connect(twitchApi_, &TwitchApiClient::followedChannelsReady, this, [this](const QJsonArray &channels) {
        if (!followersList_)
            return;
        followersList_->clear();
        QVector<QJsonObject> sorted;
        sorted.reserve(channels.size());
        for (const QJsonValue &value : channels)
            sorted.append(value.toObject());
        std::sort(sorted.begin(), sorted.end(), [](const QJsonObject &left, const QJsonObject &right) {
            const bool leftLive = left.value(QStringLiteral("is_live")).toBool();
            const bool rightLive = right.value(QStringLiteral("is_live")).toBool();
            if (leftLive != rightLive)
                return leftLive;
            return left.value(QStringLiteral("viewer_count")).toInt() > right.value(QStringLiteral("viewer_count")).toInt();
        });
        for (const QJsonObject &profile : sorted) {
            const QString login = profile.value(QStringLiteral("login")).toString();
            const QString displayName = profile.value(QStringLiteral("display_name")).toString(login);
            const bool live = profile.value(QStringLiteral("is_live")).toBool();
            const int viewers = profile.value(QStringLiteral("viewer_count")).toInt();
            const QString label = live
                ? QStringLiteral("●  %1  ·  %2 зрителей").arg(displayName).arg(viewers)
                : QStringLiteral("%1  ·  офлайн").arg(displayName);
            auto *item = new QListWidgetItem(label);
            item->setData(Qt::UserRole, login);
            const QString game = profile.value(QStringLiteral("game_name")).toString();
            const QString title = profile.value(QStringLiteral("stream_title")).toString();
            item->setToolTip(live ? QStringLiteral("%1\n%2").arg(game, title) : login);
            followersList_->addItem(item);
        }
        followersStatus_->setText(QStringLiteral("Загружено каналов: %1").arg(channels.size()));
    });
    connect(twitchApi_, &TwitchApiClient::channelPointsReady, this, [this](const QString &login, int balance, const QString &pointsName, const QString &) {
        const QString suffix = pointsName.isEmpty()
            ? QString::number(balance)
            : QStringLiteral("%1 %2").arg(balance).arg(pointsName);
        channelPointsText_.insert(login, suffix);
        refreshChannelList();
    });
    connect(twitchApi_, &TwitchApiClient::errorOccurred, this, [this](const QString &message) {
        if (followersStatus_)
            followersStatus_->setText(message);
    });
    connect(farmEngine_, &TwitchFarmEngine::statusChanged, this, [this](const QString &status) {
        if (farmStatus_)
            farmStatus_->setText(status);
        if (farmToggleButton_)
            farmToggleButton_->setText(farmEngine_->isRunning() ? QStringLiteral("Остановить фарм") : QStringLiteral("Запустить фарм"));
        if (addChannelButton_)
            addChannelButton_->setEnabled(!farmEngine_->isRunning());
        if (removeChannelButton_)
            removeChannelButton_->setEnabled(!farmEngine_->isRunning());
    });
    connect(farmEngine_, &TwitchFarmEngine::activeSlotsChanged, this, [this](const QJsonArray &slotData) {
        if (!farmSlots_)
            return;
        QStringList names;
        for (const QJsonValue &value : slotData) {
            const QJsonObject slot = value.toObject();
            names.append(QStringLiteral("@%1").arg(slot.value(QStringLiteral("login")).toString()));
        }
        farmSlots_->setText(names.isEmpty()
            ? QStringLiteral("Активные слоты: —")
            : QStringLiteral("Активные слоты: %1").arg(names.join(QStringLiteral("  ·  "))));
    });
    connect(farmEngine_, &TwitchFarmEngine::logMessage, this, [](const QString &message) {
        AppLogger::write(QStringLiteral("INFO"), message);
    });
    connect(twitchAuth_, &TwitchAuthManager::failed, this, [this](const QString &message) {
        if (authStatus_)
            authStatus_->setText(message);
        if (authButton_)
            authButton_->setEnabled(true);
        if (welcomeLoginButton_) {
            welcomeLoginButton_->setEnabled(true);
            welcomeLoginButton_->setText(QStringLiteral("Повторить подключение"));
        }
        if (farmToggleButton_)
            farmToggleButton_->setEnabled(false);
        if (initializationOverlay_ && initializationOverlay_->isVisible())
            showWelcomeOverlay(message);
        else if (welcomeStatus_)
            welcomeStatus_->setText(message);
    });
    buildInterface();
    buildAuthOverlays();
    applyTheme();
    if (twitchAuth_->restoreSession()) {
        initializationOverlay_->show();
        initializationOverlay_->raise();
    } else {
        showWelcomeOverlay();
    }

    animationTimer_ = new QTimer(this);
    connect(animationTimer_, &QTimer::timeout, this, [this] {
        animationFrame_ = (animationFrame_ + 1) % 60;
        if (status_)
            status_->setProperty("pulse", animationFrame_ % 30 < 15);
    });
    animationTimer_->start(80);
}

QWidget *MainWindow::createPage(const QString &title, const QString &description)
{
    auto *page = new QWidget;
    auto *layout = new QVBoxLayout(page);
    layout->setContentsMargins(28, 26, 28, 28);
    layout->setSpacing(12);

    auto *heading = new QLabel(title);
    heading->setObjectName(QStringLiteral("pageTitle"));
    auto *hint = new QLabel(description);
    hint->setObjectName(QStringLiteral("pageHint"));
    hint->setWordWrap(true);

    layout->addWidget(heading);
    layout->addWidget(hint);
    if (title == QStringLiteral("Каналы")) {
        auto *activePanel = new QFrame;
        activePanel->setObjectName(QStringLiteral("activePanel"));
        auto *activeLayout = new QVBoxLayout(activePanel);
        activeLayout->setContentsMargins(14, 12, 14, 12);
        activeLayout->setSpacing(8);
        auto *activeCaption = new QLabel(QStringLiteral("АКТИВНЫЙ ФАРМ СЕЙЧАС"));
        activeCaption->setObjectName(QStringLiteral("sectionCaption"));
        farmStatus_ = new QLabel(QStringLiteral("Фарм не запущен"));
        farmStatus_->setObjectName(QStringLiteral("farmStatus"));
        farmSlots_ = new QLabel(QStringLiteral("Слоты 1 и 2 · ожидание запуска"));
        farmSlots_->setObjectName(QStringLiteral("farmSlots"));
        activeLayout->addWidget(activeCaption);
        activeLayout->addWidget(farmStatus_);
        activeLayout->addWidget(farmSlots_);
        layout->addWidget(activePanel);

        auto *panel = new QFrame;
        panel->setObjectName(QStringLiteral("authPanel"));
        auto *panelLayout = new QVBoxLayout(panel);
        panelLayout->setContentsMargins(20, 18, 20, 18);
        panelLayout->setSpacing(12);

        auto *panelTitle = new QLabel(QStringLiteral("Подключение Twitch"));
        panelTitle->setObjectName(QStringLiteral("authTitle"));
        authStatus_ = new QLabel(QStringLiteral("Аккаунт Twitch не подключён"));
        authStatus_->setObjectName(QStringLiteral("authStatus"));
        authCode_ = new QLabel(QStringLiteral("Код появится после запроса"));
        authCode_->setObjectName(QStringLiteral("authCode"));
        authCode_->setTextInteractionFlags(Qt::TextSelectableByMouse);

        authButton_ = new QPushButton(QStringLiteral("Подключить Twitch"));
        authButton_->setObjectName(QStringLiteral("primaryButton"));
        browserButton_ = new QPushButton(QStringLiteral("Открыть страницу подтверждения"));
        browserButton_->setObjectName(QStringLiteral("secondaryButton"));
        browserButton_->setEnabled(false);
        logoutButton_ = new QPushButton(QStringLiteral("Отключить Twitch"));
        logoutButton_->setObjectName(QStringLiteral("secondaryButton"));
        logoutButton_->setEnabled(false);

        panelLayout->addWidget(panelTitle);
        panelLayout->addWidget(authStatus_);
        panelLayout->addWidget(authCode_);
        panelLayout->addWidget(authButton_);
        panelLayout->addWidget(browserButton_);
        panelLayout->addWidget(logoutButton_);
        panel->hide();

        auto *channelsPanel = new QFrame;
        channelsPanel->setObjectName(QStringLiteral("channelsPanel"));
        auto *channelsLayout = new QVBoxLayout(channelsPanel);
        channelsLayout->setContentsMargins(20, 18, 20, 18);
        channelsLayout->setSpacing(10);

        auto *channelsTitle = new QLabel(QStringLiteral("Каналы для фарминга"));
        channelsTitle->setObjectName(QStringLiteral("authTitle"));
        channelList_ = new QListWidget;
        channelList_->setObjectName(QStringLiteral("channelList"));
        channelList_->setMinimumHeight(150);
        channelInput_ = new QLineEdit;
        channelInput_->setObjectName(QStringLiteral("channelInput"));
        channelInput_->setPlaceholderText(QStringLiteral("Twitch-логин или ссылка Kick"));
        channelStatus_ = new QLabel(QStringLiteral("Каналы сохраняются локально."));
        channelStatus_->setObjectName(QStringLiteral("channelStatus"));

        auto *channelButtons = new QHBoxLayout;
        addChannelButton_ = new QPushButton(QStringLiteral("Добавить канал"));
        addChannelButton_->setObjectName(QStringLiteral("primaryButton"));
        removeChannelButton_ = new QPushButton(QStringLiteral("Удалить выбранный"));
        removeChannelButton_->setObjectName(QStringLiteral("secondaryButton"));
        channelButtons->addWidget(addChannelButton_);
        channelButtons->addWidget(removeChannelButton_);

        channelsLayout->addWidget(channelsTitle);
        channelsLayout->addWidget(channelList_);
        channelsLayout->addWidget(channelInput_);
        channelsLayout->addLayout(channelButtons);
        channelsLayout->addWidget(channelStatus_);
        farmToggleButton_ = new QPushButton(QStringLiteral("Запустить фарм"));
        farmToggleButton_->setObjectName(QStringLiteral("primaryButton"));
        farmToggleButton_->setEnabled(false);
        channelsLayout->addWidget(farmToggleButton_);
        layout->addWidget(channelsPanel);
        refreshChannelList();

        connect(addChannelButton_, &QPushButton::clicked, this, [this] {
            QString normalized;
            if (!config_.addChannel(channelInput_->text(), &normalized)) {
                channelStatus_->setText(QStringLiteral("Некорректный канал или он уже добавлен."));
                return;
            }
            channelInput_->clear();
            refreshChannelList();
            if (!normalized.startsWith(QStringLiteral("kick:")) && twitchAuth_->isAuthenticated())
                twitchApi_->fetchChannelPoints(normalized);
            channelStatus_->setText(QStringLiteral("Добавлен канал · %1").arg(normalized));
        });
        connect(channelInput_, &QLineEdit::returnPressed, addChannelButton_, &QPushButton::click);
        connect(farmToggleButton_, &QPushButton::clicked, this, [this] {
            if (farmEngine_->isRunning()) {
                farmEngine_->stop();
                return;
            }
            farmEngine_->setChannels(config_.channels());
            farmEngine_->start();
        });
        connect(removeChannelButton_, &QPushButton::clicked, this, [this] {
            if (!channelList_->currentItem()) {
                channelStatus_->setText(QStringLiteral("Сначала выбери канал."));
                return;
            }
            const QString channel = channelList_->currentItem()->data(Qt::UserRole).toString();
            if (config_.removeChannel(channel)) {
                refreshChannelList();
                channelStatus_->setText(QStringLiteral("Канал удалён · %1").arg(channel));
            } else {
                channelStatus_->setText(QStringLiteral("Не удалось сохранить изменения."));
            }
        });

        connect(authButton_, &QPushButton::clicked, this, [this] {
            authButton_->setEnabled(false);
            authButton_->setText(QStringLiteral("Подключение…"));
            authCode_->setText(QStringLiteral("Ожидание кода…"));
            browserButton_->setEnabled(false);
            twitchAuth_->startLogin();
        });
        connect(browserButton_, &QPushButton::clicked, this, [this] {
            if (!verificationUrl_.isEmpty())
                QDesktopServices::openUrl(QUrl(verificationUrl_));
        });
        connect(logoutButton_, &QPushButton::clicked, this, [this] {
            farmEngine_->stop();
            farmEngine_->setCredentials(QString(), QString());
            farmToggleButton_->setEnabled(false);
            twitchAuth_->logout();
            authButton_->setText(QStringLiteral("Подключить Twitch"));
            authCode_->setText(QStringLiteral("Код появится после запроса"));
            logoutButton_->setEnabled(false);
            showWelcomeOverlay(QStringLiteral("Аккаунт Twitch отключён. Подключи его снова для запуска фарма."));
        });
    }
    if (title == QStringLiteral("События и журнал")) {
        auto *panel = new QFrame;
        panel->setObjectName(QStringLiteral("channelsPanel"));
        auto *panelLayout = new QVBoxLayout(panel);
        panelLayout->setContentsMargins(16, 14, 16, 14);
        panelLayout->setSpacing(10);
        auto *panelTitle = new QLabel(QStringLiteral("Журнал приложения"));
        panelTitle->setObjectName(QStringLiteral("authTitle"));
        auto *logStatus = new QLabel(QStringLiteral("Файл журнала C++-версии"));
        logStatus->setObjectName(QStringLiteral("channelStatus"));
        auto *logList = new QListWidget;
        logList->setObjectName(QStringLiteral("channelList"));
        logList->setMinimumHeight(360);
        auto *buttons = new QHBoxLayout;
        auto *refreshButton = new QPushButton(QStringLiteral("Обновить"));
        refreshButton->setObjectName(QStringLiteral("secondaryButton"));
        auto *openButton = new QPushButton(QStringLiteral("Открыть файл журнала"));
        openButton->setObjectName(QStringLiteral("secondaryButton"));
        auto *clearButton = new QPushButton(QStringLiteral("Очистить журнал"));
        clearButton->setObjectName(QStringLiteral("secondaryButton"));
        buttons->addWidget(refreshButton);
        buttons->addWidget(openButton);
        buttons->addWidget(clearButton);
        panelLayout->addWidget(panelTitle);
        panelLayout->addWidget(logStatus);
        panelLayout->addWidget(logList, 1);
        panelLayout->addLayout(buttons);
        layout->addWidget(panel, 1);
        const auto loadLog = [logList, logStatus] {
            logList->clear();
            QFile file(AppLogger::logFilePath());
            if (!file.exists()) {
                logStatus->setText(QStringLiteral("Записей пока нет."));
                return;
            }
            if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
                logStatus->setText(QStringLiteral("Не удалось прочитать файл журнала."));
                return;
            }
            QTextStream stream(&file);
            stream.setEncoding(QStringConverter::Utf8);
            QStringList lines;
            while (!stream.atEnd())
                lines.append(stream.readLine());
            const int first = qMax(0, lines.size() - 500);
            for (int i = first; i < lines.size(); ++i)
                logList->addItem(lines.at(i));
            logStatus->setText(QStringLiteral("Показано записей: %1").arg(logList->count()));
            if (logList->count() > 0)
                logList->scrollToBottom();
        };
        connect(refreshButton, &QPushButton::clicked, this, loadLog);
        connect(openButton, &QPushButton::clicked, this, [] {
            QDesktopServices::openUrl(QUrl::fromLocalFile(AppLogger::logFilePath()));
        });
        connect(clearButton, &QPushButton::clicked, this, [logList, logStatus] {
            QFile file(AppLogger::logFilePath());
            if (file.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text)) {
                logList->clear();
                logStatus->setText(QStringLiteral("Журнал очищен."));
            } else {
                logStatus->setText(QStringLiteral("Не удалось очистить журнал."));
            }
        });
        loadLog();
    }
    if (title == QStringLiteral("Настройки")) {
        auto *panel = new QFrame;
        panel->setObjectName(QStringLiteral("channelsPanel"));
        auto *panelLayout = new QVBoxLayout(panel);
        panelLayout->setContentsMargins(16, 14, 16, 14);
        panelLayout->setSpacing(10);
        auto *panelTitle = new QLabel(QStringLiteral("Хранение данных"));
        panelTitle->setObjectName(QStringLiteral("authTitle"));
        auto *path = new QLabel(QStringLiteral("Папка настроек: %1").arg(config_.directory()));
        path->setObjectName(QStringLiteral("channelStatus"));
        path->setWordWrap(true);
        auto *openFolder = new QPushButton(QStringLiteral("Открыть папку приложения"));
        openFolder->setObjectName(QStringLiteral("secondaryButton"));
        connect(openFolder, &QPushButton::clicked, this, [this] {
            QDesktopServices::openUrl(QUrl::fromLocalFile(config_.directory()));
        });
        panelLayout->addWidget(panelTitle);
        panelLayout->addWidget(path);
        panelLayout->addWidget(openFolder, 0, Qt::AlignLeft);
        layout->addWidget(panel);
    }
    if (title == QStringLiteral("Фолловеры")) {
        auto *panel = new QFrame;
        panel->setObjectName(QStringLiteral("channelsPanel"));
        auto *panelLayout = new QVBoxLayout(panel);
        panelLayout->setContentsMargins(20, 18, 20, 18);
        panelLayout->setSpacing(10);

        auto *panelTitle = new QLabel(QStringLiteral("Подписки Twitch"));
        panelTitle->setObjectName(QStringLiteral("authTitle"));
        followersStatus_ = new QLabel(QStringLiteral("Подключи Twitch для загрузки подписок."));
        followersStatus_->setObjectName(QStringLiteral("channelStatus"));
        followersList_ = new QListWidget;
        followersList_->setObjectName(QStringLiteral("channelList"));
        followersList_->setMinimumHeight(300);
        refreshFollowersButton_ = new QPushButton(QStringLiteral("Обновить подписки"));
        refreshFollowersButton_->setObjectName(QStringLiteral("secondaryButton"));
        addFollowerButton_ = new QPushButton(QStringLiteral("Добавить выбранный канал"));
        addFollowerButton_->setObjectName(QStringLiteral("primaryButton"));

        panelLayout->addWidget(panelTitle);
        panelLayout->addWidget(followersStatus_);
        panelLayout->addWidget(followersList_);
        panelLayout->addWidget(refreshFollowersButton_);
        panelLayout->addWidget(addFollowerButton_);
        layout->addWidget(panel);

        connect(refreshFollowersButton_, &QPushButton::clicked, this, [this] {
            followersStatus_->setText(QStringLiteral("Загружаю подписки Twitch…"));
            twitchApi_->fetchFollowedChannels();
        });
        connect(addFollowerButton_, &QPushButton::clicked, this, [this] {
            if (!followersList_->currentItem()) {
                followersStatus_->setText(QStringLiteral("Сначала выбери канал."));
                return;
            }
            const QString login = followersList_->currentItem()->data(Qt::UserRole).toString();
            QString normalized;
            if (config_.addChannel(login, &normalized)) {
                refreshChannelList();
                if (twitchAuth_->isAuthenticated())
                    twitchApi_->fetchChannelPoints(normalized);
                followersStatus_->setText(QStringLiteral("Добавлен канал · %1").arg(normalized));
            } else {
                followersStatus_->setText(QStringLiteral("Канал уже добавлен или не удалось сохранить."));
            }
        });
    }
    layout->addStretch();
    return page;
}

void MainWindow::buildInterface()
{
    auto *root = new QWidget;
    root->setObjectName(QStringLiteral("appRoot"));
    auto *outer = new QVBoxLayout(root);
    outer->setContentsMargins(0, 0, 0, 0);
    outer->setSpacing(0);

    auto *topbar = new QFrame;
    topbar->setObjectName(QStringLiteral("topbar"));
    topbar->setFixedHeight(54);
    auto *topLayout = new QHBoxLayout(topbar);
    topLayout->setContentsMargins(16, 7, 14, 7);
    topLayout->setSpacing(12);
    auto *search = new QLineEdit;
    search->setObjectName(QStringLiteral("globalSearch"));
    search->addAction(IconFactory::icon(QStringLiteral("search"), QColor("#9C91B1"), 16), QLineEdit::LeadingPosition);
    search->setPlaceholderText(QStringLiteral("Поиск каналов..."));
    search->setMaximumWidth(310);
    topLayout->addWidget(search, 1);
    topLayout->addStretch();
    auto *farmPill = new QLabel(QStringLiteral("●  ФАРМ TWITCH"));
    farmPill->setObjectName(QStringLiteral("topPill"));
    topLayout->addWidget(farmPill);
    auto *pointsPill = new QLabel(QStringLiteral("◉  Очки Twitch"));
    pointsPill->setObjectName(QStringLiteral("topMeta"));
    topLayout->addWidget(pointsPill);
    auto *timerPill = new QLabel(QStringLiteral("СЕССИЯ"));
    timerPill->setObjectName(QStringLiteral("topMeta"));
    topLayout->addWidget(timerPill);
    outer->addWidget(topbar);

    auto *body = new QWidget;
    auto *bodyLayout = new QHBoxLayout(body);
    bodyLayout->setContentsMargins(0, 0, 0, 0);
    bodyLayout->setSpacing(0);

    auto *sidebar = new QFrame;
    sidebar->setObjectName(QStringLiteral("sidebar"));
    sidebar->setFixedWidth(238);
    auto *side = new QVBoxLayout(sidebar);
    side->setContentsMargins(12, 16, 12, 12);
    side->setSpacing(7);

    auto *logo = new QLabel;
    logo->setObjectName(QStringLiteral("brandIcon"));
    logo->setAlignment(Qt::AlignCenter);
    logo->setFixedSize(54, 54);
    logo->setPixmap(IconFactory::pixmap(QStringLiteral("twitch"), QColor("#FFFFFF"), 34));
    side->addWidget(logo);
    auto *brand = new QLabel(QStringLiteral("TWITCH FARMING"));
    brand->setObjectName(QStringLiteral("brand"));
    brand->setAlignment(Qt::AlignCenter);
    side->addWidget(brand);
    side->addSpacing(12);

    navigation_ = new QListWidget;
    navigation_->setObjectName(QStringLiteral("navigation"));
    const QStringList iconNames{QStringLiteral("channels"), QStringLiteral("drops"), QStringLiteral("followers"), QStringLiteral("settings"), QStringLiteral("bets"), QStringLiteral("events"), QStringLiteral("about")};
    for (int i = 0; i < pageNames.size(); ++i) {
        auto *item = new QListWidgetItem(IconFactory::icon(iconNames.at(i), QColor("#B8AEC9"), 18), pageNames.at(i));
        navigation_->addItem(item);
    }
    navigation_->setCurrentRow(0);
    side->addWidget(navigation_, 1);

    auto *account = new QFrame;
    account->setObjectName(QStringLiteral("accountFooter"));
    auto *accountLayout = new QHBoxLayout(account);
    accountLayout->setContentsMargins(9, 8, 9, 8);
    auto *accountAvatar = new QLabel(QStringLiteral("G"));
    accountAvatar->setObjectName(QStringLiteral("accountAvatar"));
    accountAvatar->setFixedSize(34, 34);
    accountAvatar->setAlignment(Qt::AlignCenter);
    accountNameLabel_ = new QLabel(QStringLiteral("АККАУНТ НЕ ПОДКЛЮЧЁН"));
    accountNameLabel_->setObjectName(QStringLiteral("accountName"));
    accountLayout->addWidget(accountAvatar);
    accountLayout->addWidget(accountNameLabel_, 1);
    side->addWidget(account);
    status_ = new QLabel(QStringLiteral("●  NATIVE C++ · PREVIEW"));
    status_->setObjectName(QStringLiteral("status"));
    side->addWidget(status_);

    pages_ = new QStackedWidget;
    pages_->setObjectName(QStringLiteral("pages"));
    pages_->addWidget(createPage(QStringLiteral("Каналы"), QStringLiteral("Управление каналами и автоматическим просмотром Twitch.")));
    pages_->addWidget(createPage(QStringLiteral("Инвентарь Drops"), QStringLiteral("Кампании, прогресс просмотра и полученные награды Twitch.")));
    pages_->addWidget(createPage(QStringLiteral("Фолловеры"), QStringLiteral("Подписки Twitch с быстрым добавлением каналов в фарм.")));
    pages_->addWidget(createPage(QStringLiteral("Настройки"), QStringLiteral("Аккаунты, параметры приложения и поведение фарма.")));
    pages_->addWidget(createPage(QStringLiteral("Настройки прогнозов"), QStringLiteral("Стратегии ставок, лимиты и фильтры участников.")));
    pages_->addWidget(createPage(QStringLiteral("События и журнал"), QStringLiteral("Состояние фоновых задач и журнал работы приложения.")));
    pages_->addWidget(createPage(QStringLiteral("О проекте"), QStringLiteral("Нативная версия Twitch Farming на C++ и Qt 6.")));

    bodyLayout->addWidget(sidebar);
    bodyLayout->addWidget(pages_, 1);
    outer->addWidget(body, 1);
    setCentralWidget(root);

    connect(navigation_, &QListWidget::currentRowChanged, pages_, &QStackedWidget::setCurrentIndex);
    connect(search, &QLineEdit::textChanged, this, [this](const QString &value) {
        if (!channelList_)
            return;
        for (int i = 0; i < channelList_->count(); ++i) {
            auto *item = channelList_->item(i);
            item->setHidden(!item->text().contains(value, Qt::CaseInsensitive));
        }
    });
}

void MainWindow::buildAuthOverlays()
{
    auto *root = centralWidget();
    initializationOverlay_ = new QFrame(root);
    initializationOverlay_->setObjectName(QStringLiteral("initializationOverlay"));
    auto *initialOuter = new QVBoxLayout(initializationOverlay_);
    initialOuter->setContentsMargins(24, 24, 24, 24);
    initialOuter->addStretch();
    auto *initialCard = new QFrame;
    initialCard->setObjectName(QStringLiteral("initializationCard"));
    initialCard->setMaximumWidth(430);
    auto *initialLayout = new QVBoxLayout(initialCard);
    initialLayout->setContentsMargins(28, 26, 28, 26);
    initialLayout->setSpacing(13);
    auto *initialLogo = new QLabel;
    initialLogo->setAlignment(Qt::AlignCenter);
    initialLogo->setPixmap(IconFactory::pixmap(QStringLiteral("twitch"), QColor("#FFFFFF"), 42));
    initialLayout->addWidget(initialLogo);
    auto *initialTitle = new QLabel(QStringLiteral("Инициализация Twitch Farming"));
    initialTitle->setObjectName(QStringLiteral("overlayTitle"));
    initialTitle->setAlignment(Qt::AlignCenter);
    initialLayout->addWidget(initialTitle);
    initializationText_ = new QLabel(QStringLiteral("Проверяем сохранённую сессию и подготавливаем приложение."));
    initializationText_->setObjectName(QStringLiteral("overlayText"));
    initializationText_->setAlignment(Qt::AlignCenter);
    initializationText_->setWordWrap(true);
    initialLayout->addWidget(initializationText_);
    auto *progress = new QProgressBar;
    progress->setRange(0, 0);
    progress->setTextVisible(false);
    progress->setFixedHeight(5);
    initialLayout->addWidget(progress);
    initialOuter->addWidget(initialCard, 0, Qt::AlignHCenter);
    initialOuter->addStretch();
    initializationOverlay_->setGeometry(root->rect());
    initializationOverlay_->hide();

    welcomeOverlay_ = new QFrame(root);
    welcomeOverlay_->setObjectName(QStringLiteral("welcomeOverlay"));
    auto *welcomeOuter = new QVBoxLayout(welcomeOverlay_);
    welcomeOuter->setContentsMargins(24, 24, 24, 24);
    welcomeOuter->addStretch();
    auto *welcomeCard = new QFrame;
    welcomeCard->setObjectName(QStringLiteral("welcomeCard"));
    welcomeCard->setMaximumWidth(470);
    auto *welcomeLayout = new QVBoxLayout(welcomeCard);
    welcomeLayout->setContentsMargins(30, 26, 30, 26);
    welcomeLayout->setSpacing(13);
    auto *welcomeLogo = new QLabel;
    welcomeLogo->setAlignment(Qt::AlignCenter);
    welcomeLogo->setPixmap(IconFactory::pixmap(QStringLiteral("twitch"), QColor("#FFFFFF"), 48));
    welcomeLayout->addWidget(welcomeLogo);
    auto *welcomeTitle = new QLabel(QStringLiteral("Добро пожаловать в Twitch Farming"));
    welcomeTitle->setObjectName(QStringLiteral("overlayTitle"));
    welcomeTitle->setAlignment(Qt::AlignCenter);
    welcomeTitle->setWordWrap(true);
    welcomeLayout->addWidget(welcomeTitle);
    auto *welcomeDescription = new QLabel(QStringLiteral("Подключи Twitch, чтобы использовать Channel Points и автоматический просмотр. Kick и Drops будут доступны после переноса соответствующих модулей."));
    welcomeDescription->setObjectName(QStringLiteral("overlayText"));
    welcomeDescription->setAlignment(Qt::AlignCenter);
    welcomeDescription->setWordWrap(true);
    welcomeLayout->addWidget(welcomeDescription);
    welcomeCode_ = new QLabel(QStringLiteral("Нажми «Войти через Twitch»"));
    welcomeCode_->setObjectName(QStringLiteral("welcomeCode"));
    welcomeCode_->setAlignment(Qt::AlignCenter);
    welcomeLayout->addWidget(welcomeCode_);
    auto *login = new QPushButton(QStringLiteral("Войти через Twitch"));
    welcomeLoginButton_ = login;
    login->setObjectName(QStringLiteral("primaryButton"));
    login->setIcon(IconFactory::icon(QStringLiteral("login"), QColor("#FFFFFF"), 17));
    login->setMinimumHeight(42);
    connect(login, &QPushButton::clicked, this, [this, login] {
        login->setEnabled(false);
        login->setText(QStringLiteral("Запрашиваю код…"));
        welcomeCode_->setText(QStringLiteral("Получение кода подтверждения"));
        welcomeStatus_->setText(QStringLiteral("Подключаюсь к Twitch…"));
        twitchAuth_->startLogin();
    });
    welcomeLayout->addWidget(login);
    auto *open = new QPushButton(QStringLiteral("Открыть страницу подтверждения"));
    open->setObjectName(QStringLiteral("secondaryButton"));
    open->setIcon(IconFactory::icon(QStringLiteral("external"), QColor("#C7B9DD"), 16));
    open->setEnabled(false);
    browserButton_ = open;
    connect(open, &QPushButton::clicked, this, [this] {
        if (!verificationUrl_.isEmpty())
            QDesktopServices::openUrl(QUrl(verificationUrl_));
    });
    welcomeLayout->addWidget(open);
    welcomeStatus_ = new QLabel(QStringLiteral("После нажатия откроется страница подтверждения Twitch."));
    welcomeStatus_->setObjectName(QStringLiteral("overlayText"));
    welcomeStatus_->setAlignment(Qt::AlignCenter);
    welcomeStatus_->setWordWrap(true);
    welcomeLayout->addWidget(welcomeStatus_);
    welcomeOuter->addWidget(welcomeCard, 0, Qt::AlignHCenter);
    welcomeOuter->addStretch();
    welcomeOverlay_->setGeometry(root->rect());
    welcomeOverlay_->hide();
}

void MainWindow::showWelcomeOverlay(const QString &message)
{
    if (!welcomeOverlay_)
        return;
    if (initializationOverlay_)
        initializationOverlay_->hide();
    if (welcomeStatus_ && !message.isEmpty())
        welcomeStatus_->setText(message);
    welcomeOverlay_->setGeometry(centralWidget()->rect());
    welcomeOverlay_->show();
    welcomeOverlay_->raise();
}

void MainWindow::resizeEvent(QResizeEvent *event)
{
    QMainWindow::resizeEvent(event);
    if (centralWidget()) {
        if (initializationOverlay_)
            initializationOverlay_->setGeometry(centralWidget()->rect());
        if (welcomeOverlay_)
            welcomeOverlay_->setGeometry(centralWidget()->rect());
    }
}

void MainWindow::refreshChannelList()
{
    if (!channelList_)
        return;
    channelList_->clear();
    for (const QString &channel : config_.channels()) {
        const bool kick = channel.startsWith(QStringLiteral("kick:"));
        const QString label = kick
            ? QStringLiteral("KICK  ·  %1").arg(channel.mid(5))
            : QStringLiteral("TWITCH  ·  %1").arg(channel);
        const QString points = channelPointsText_.value(channel);
        const QString fullLabel = points.isEmpty() ? label : label + QStringLiteral("  ·  ") + points;
        auto *item = new QListWidgetItem(IconFactory::icon(kick ? QStringLiteral("kick") : QStringLiteral("twitch"), kick ? QColor("#53E3A6") : QColor("#A970FF"), 20), fullLabel);
        item->setData(Qt::UserRole, channel);
        channelList_->addItem(item);
    }
}

void MainWindow::applyTheme()
{
    setStyleSheet(QStringLiteral(R"(
        QWidget { color:#F0EDF7; font-family:"Segoe UI"; font-size:9pt; }
        QMainWindow, #appRoot, #pages { background:#0C0C15; }
        QLabel { background:transparent; border:0; }
        #topbar { background:#10101A; border-bottom:1px solid #28263A; }
        #globalSearch { background:#191725; border:1px solid #514071; border-radius:15px; padding:6px 12px; color:#EEE8FA; }
        #globalSearch:focus { border-color:#A36BFF; }
        #topPill { color:#75DDB2; background:#1B2928; border:1px solid #315747; border-radius:10px; padding:5px 9px; font-size:8pt; font-weight:800; }
        #topMeta { color:#BDB5CC; font-size:8pt; padding:4px; }
        #sidebar { background:#11101B; border-right:1px solid #2B263D; }
        #brandIcon { background:#914DE8; border:0; border-radius:14px; }
        #brand { color:#F5F1FF; font-size:14pt; font-weight:900; letter-spacing:1px; padding:2px 0 8px; }
        #navigation { background:transparent; border:0; outline:0; }
        #navigation::item { min-height:43px; padding:0 12px; margin:2px 0; border-radius:9px; color:#AFA9C0; }
        #navigation::item:hover { background:#211D31; color:white; }
        #navigation::item:selected { background:#392653; border:1px solid #63458C; color:#E9DBFF; }
        #accountFooter { background:#191724; border:1px solid #322A43; border-radius:9px; }
        #accountAvatar { background:#A51A82; border-radius:17px; color:white; font-size:13pt; font-weight:900; }
        #accountName { color:#E8E2F2; font-weight:700; }
        #status { color:#9F8ABF; padding:7px 4px 0; font-size:8pt; }
        #pageTitle { color:#FFFFFF; font-size:20pt; font-weight:900; }
        #pageHint { color:#918BA2; font-size:9pt; }
        #activePanel { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #211B31,stop:1 #171522); border:1px solid #45365E; border-radius:12px; }
        #sectionCaption { color:#B596FF; font-size:8pt; font-weight:900; letter-spacing:1px; }
        #farmStatus { color:#9CE8C7; font-size:10pt; font-weight:800; }
        #farmSlots { color:#C5B9D8; font-size:9pt; }
        #authPanel, #channelsPanel { background:#171522; border:1px solid #37314D; border-radius:11px; }
        #authTitle { color:#F2EDFF; font-size:11pt; font-weight:800; }
        #authStatus, #channelStatus { color:#AAA2B9; }
        #authCode { color:#D8C5FF; font-size:12pt; font-weight:800; }
        #channelList { background:#11101A; border:1px solid #302B40; border-radius:8px; padding:5px; }
        #channelList::item { padding:9px; border-radius:6px; }
        #channelList::item:selected { background:#352253; color:#F1E8FF; }
        QLineEdit { background:#11101A; border:1px solid #383247; border-radius:7px; padding:8px; color:#F4F1F9; selection-background-color:#7950BD; }
        QPushButton { background:#211E2C; border:1px solid #383247; color:#D2CBE0; padding:8px 12px; border-radius:7px; font-weight:700; }
        QPushButton:hover { background:#302640; border-color:#7656A2; color:white; }
        QPushButton:disabled { color:#696575; background:#181720; border-color:#282632; }
        QPushButton#primaryButton { background:#8748E8; border:1px solid #9D69F4; color:white; }
        QPushButton#primaryButton:hover { background:#995CF5; }
        #initializationOverlay, #welcomeOverlay { background:rgba(8,7,14,238); border:0; }
        #initializationCard, #welcomeCard { background:#171522; border:1px solid #594176; border-radius:15px; }
        #overlayTitle { color:#F5F0FF; font-size:17pt; font-weight:900; padding:3px; }
        #overlayText { color:#AAA2B9; font-size:9pt; padding:4px; }
        #welcomeCode { color:#D8C1FF; background:#100E19; border:1px solid #45365E; border-radius:9px; padding:13px; font-family:Consolas; font-size:18pt; font-weight:900; letter-spacing:2px; }
        QProgressBar { background:#100E19; border:0; border-radius:3px; max-height:5px; }
        QProgressBar::chunk { background:#9856F0; border-radius:3px; }
        QScrollBar:vertical { background:transparent; width:8px; margin:2px; }
        QScrollBar::handle:vertical { background:#51475C; min-height:28px; border-radius:4px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; height:0; }
    )"));
}
