#include "mainwindow.h"
#include "twitchauth.h"

#include <QFrame>
#include <QDesktopServices>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QListWidgetItem>
#include <QPainter>
#include <QPushButton>
#include <QUrl>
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
    connect(twitchAuth_, &TwitchAuthManager::authenticated, this, [this](const QString &username, const QString &) {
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
    });
    connect(twitchAuth_, &TwitchAuthManager::failed, this, [this](const QString &message) {
        if (authStatus_)
            authStatus_->setText(message);
        if (authButton_)
            authButton_->setEnabled(true);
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
            channelStatus_->setText(QStringLiteral("Добавлен канал · %1").arg(normalized));
        });
        connect(channelInput_, &QLineEdit::returnPressed, addChannelButton_, &QPushButton::click);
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
            twitchAuth_->logout();
            authButton_->setText(QStringLiteral("Подключить Twitch"));
            authCode_->setText(QStringLiteral("Код появится после запроса"));
            logoutButton_->setEnabled(false);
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
        auto *item = new QListWidgetItem(label);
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
