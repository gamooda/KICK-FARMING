#include "mainwindow.h"
#include "twitchauth.h"
#include "twitchapiclient.h"
#include "twitchfarmengine.h"
#include "applogger.h"

#include <QFrame>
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

namespace {
const QStringList pageNames{
    QStringLiteral("Каналы"),
    QStringLiteral("Фолловеры"),
    QStringLiteral("Drops"),
    QStringLiteral("Прогнозы"),
    QStringLiteral("События"),
    QStringLiteral("Настройки")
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
    });
    connect(twitchAuth_, &TwitchAuthManager::deviceCodeReady, this, [this](const QString &code, const QString &url) {
        verificationUrl_ = url;
        if (authCode_)
            authCode_->setText(code);
        if (browserButton_)
            browserButton_->setEnabled(true);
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
        if (farmToggleButton_)
            farmToggleButton_->setEnabled(false);
    });
    buildInterface();
    applyTheme();
    twitchAuth_->restoreSession();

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
        layout->addWidget(panel);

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
        farmStatus_ = new QLabel(QStringLiteral("Фарм не запущен"));
        farmStatus_->setObjectName(QStringLiteral("channelStatus"));
        farmSlots_ = new QLabel(QStringLiteral("Активные слоты: —"));
        farmSlots_->setObjectName(QStringLiteral("channelStatus"));
        farmToggleButton_ = new QPushButton(QStringLiteral("Запустить фарм"));
        farmToggleButton_->setObjectName(QStringLiteral("primaryButton"));
        farmToggleButton_->setEnabled(false);
        channelsLayout->addWidget(farmStatus_);
        channelsLayout->addWidget(farmSlots_);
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
        });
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
    auto *outer = new QHBoxLayout(root);
    outer->setContentsMargins(0, 0, 0, 0);
    outer->setSpacing(0);

    auto *sidebar = new QFrame;
    sidebar->setObjectName(QStringLiteral("sidebar"));
    sidebar->setFixedWidth(224);
    auto *side = new QVBoxLayout(sidebar);
    side->setContentsMargins(16, 20, 16, 18);
    side->setSpacing(12);

    auto *brand = new QLabel(QStringLiteral("TWITCH FARMING"));
    brand->setObjectName(QStringLiteral("brand"));
    side->addWidget(brand);

    navigation_ = new QListWidget;
    navigation_->setObjectName(QStringLiteral("navigation"));
    for (const auto &name : pageNames)
        navigation_->addItem(new QListWidgetItem(name));
    navigation_->setCurrentRow(0);
    side->addWidget(navigation_, 1);

    status_ = new QLabel(QStringLiteral("●  C++ PORT · FOUNDATION"));
    status_->setObjectName(QStringLiteral("status"));
    side->addWidget(status_);

    pages_ = new QStackedWidget;
    pages_->addWidget(createPage(QStringLiteral("Каналы"), QStringLiteral("Нативный интерфейс C++ создаётся отдельно от рабочей Python-версии. Подключение платформ и перенос логики будут добавляться поэтапно.")));
    pages_->addWidget(createPage(QStringLiteral("Фолловеры"), QStringLiteral("Модуль списка подписок Twitch и Kick ещё не перенесён.")));
    pages_->addWidget(createPage(QStringLiteral("Drops"), QStringLiteral("Модуль кампаний, прогресса и получения наград ещё не перенесён.")));
    pages_->addWidget(createPage(QStringLiteral("Прогнозы"), QStringLiteral("Модуль прогнозов и автоматизации ещё не перенесён.")));
    pages_->addWidget(createPage(QStringLiteral("События"), QStringLiteral("Модуль журнала и уведомлений ещё не перенесён.")));
    pages_->addWidget(createPage(QStringLiteral("Настройки"), QStringLiteral("Авторизация, конфигурация, локализация и обновления будут переноситься отдельно.")));

    outer->addWidget(sidebar);
    outer->addWidget(pages_, 1);
    setCentralWidget(root);

    connect(navigation_, &QListWidget::currentRowChanged,
            pages_, &QStackedWidget::setCurrentIndex);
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
        auto *item = new QListWidgetItem(fullLabel);
        item->setData(Qt::UserRole, channel);
        channelList_->addItem(item);
    }
}

void MainWindow::applyTheme()
{
    setStyleSheet(QStringLiteral(R"(
        QMainWindow, QWidget {
            background: #111014;
            color: #eeeaf4;
            font-family: "Segoe UI";
            font-size: 9pt;
        }
        #sidebar {
            background: #17141d;
            border-right: 1px solid #302a38;
        }
        #brand {
            color: #f2eaff;
            font-size: 15pt;
            font-weight: 800;
            letter-spacing: 1px;
            padding: 8px 4px 18px 4px;
        }
        #navigation {
            background: transparent;
            border: none;
            outline: none;
        }
        #navigation::item {
            min-height: 42px;
            padding-left: 14px;
            border-radius: 8px;
            color: #b9b1c4;
        }
        #navigation::item:hover {
            background: #272130;
            color: #ffffff;
        }
        #navigation::item:selected {
            background: #352449;
            color: #d8baff;
        }
        #status {
            color: #aa91c7;
            padding: 10px 6px;
            font-size: 8pt;
        }
        #pageTitle {
            color: #f4effa;
            font-size: 20pt;
            font-weight: 700;
        }
        #pageHint {
            color: #a9a1b2;
            font-size: 10pt;
        }
        QScrollBar:vertical {
            background: transparent;
            width: 9px;
            margin: 2px;
        }
        QScrollBar::handle:vertical {
            background: #51475c;
            min-height: 28px;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical:hover {
            background: #77658d;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
            background: transparent;
            height: 0;
        }
    )"));
}
