#include "mainwindow.h"
#include "twitchauth.h"
#include "twitchapiclient.h"
#include "twitchfarmengine.h"
#include "applogger.h"
#include "iconfactory.h"

#include <QApplication>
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
#include <QPainterPath>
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
#include <QShowEvent>
#include <QScreen>
#include <QGridLayout>
#include <QScrollArea>
#include <QCheckBox>
#include <QComboBox>
#include <QSlider>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QPixmap>
#include <QPointer>
#include <QScrollBar>
#include <QDateTime>
#include <QFileDialog>
#include <QSizePolicy>
#include <QStyleOptionButton>
#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QStandardPaths>
#include <QProcess>
#include <QNetworkAccessManager>
#include <QJsonDocument>
#include <QRegularExpression>
#include <QProgressBar>
#include <QScrollBar>
#include <QTemporaryFile>
#include <QDateTime>

namespace {
class SwitchCheckBox final : public QCheckBox
{
public:
    explicit SwitchCheckBox(const QString &text, QWidget *parent = nullptr)
        : QCheckBox(text, parent)
    {
        setCursor(Qt::PointingHandCursor);
        setMinimumHeight(30);
        setContentsMargins(0, 0, 0, 0);
    }

    QSize sizeHint() const override
    {
        return QSize(qMax(130, fontMetrics().horizontalAdvance(text()) + 54), 30);
    }

protected:
    void paintEvent(QPaintEvent *) override
    {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const QRectF track(0, (height() - 20) / 2.0, 38, 20);
        painter.setPen(QPen(isChecked() ? QColor("#A16BF2") : QColor("#51475F"), 1));
        painter.setBrush(isChecked() ? QColor("#8750D6") : QColor("#343041"));
        painter.drawRoundedRect(track, 10, 10);
        painter.setPen(Qt::NoPen);
        painter.setBrush(Qt::white);
        painter.drawEllipse(QRectF(isChecked() ? 21 : 3, (height() - 14) / 2.0, 14, 14));
        painter.setPen(palette().color(QPalette::WindowText));
        painter.drawText(QRect(52, 0, qMax(0, width() - 52), height()),
                         Qt::AlignVCenter | Qt::AlignLeft, text());
    }
};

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
    setMinimumSize(760, 560);
    config_.load();
    qApp->installEventFilter(this);
    twitchAuth_ = new TwitchAuthManager(this);
    imageNetwork_ = new QNetworkAccessManager(this);
    updateNetwork_ = new QNetworkAccessManager(this);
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
        sessionClock_.restart();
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
        if (settingsTwitchLogin_) settingsTwitchLogin_->hide();
        if (settingsConnectTwitch_) settingsConnectTwitch_->hide();
        if (settingsLogoutTwitch_) settingsLogoutTwitch_->show();
    });
    connect(twitchApi_, &TwitchApiClient::accountProfileReady, this, [this](const QJsonObject &profile) {
        const QString display = profile.value(QStringLiteral("display_name")).toString(profile.value(QStringLiteral("login")).toString());
        if (authStatus_)
            authStatus_->setText(QStringLiteral("Подключён Twitch · %1").arg(display));
        if (settingsTwitchName_)
            settingsTwitchName_->setText(display);
        if (settingsTwitchStatus_)
            settingsTwitchStatus_->setText(QStringLiteral("АККАУНТ ПОДКЛЮЧЁН"));
        if (settingsTwitchLogin_) settingsTwitchLogin_->hide();
        if (settingsConnectTwitch_) settingsConnectTwitch_->hide();
        if (settingsLogoutTwitch_) settingsLogoutTwitch_->show();
        if (accountNameLabel_)
            accountNameLabel_->setText(display);
        const QString avatarUrl = profile.value(QStringLiteral("profile_image_url")).toString();
        if (accountAvatarLabel_)
            loadAvatar(accountAvatarLabel_, avatarUrl, 34);
        if (settingsTwitchAvatar_)
            loadAvatar(settingsTwitchAvatar_, avatarUrl, 52);
    });
    connect(twitchApi_, &TwitchApiClient::followedChannelsReady, this, [this](const QJsonArray &channels) {
        renderFollowers(channels);
    });
    connect(twitchApi_, &TwitchApiClient::channelPointsReady, this, [this](const QString &login, int balance, const QString &pointsName, const QString &) {
        const QString suffix = pointsName.isEmpty()
            ? QString::number(balance)
            : QStringLiteral("%1 %2").arg(balance).arg(pointsName);
        channelPointsText_.insert(login, suffix);
        channelPointBalances_.insert(login, balance);
        if (topPointsLabel_) {
            int total = 0;
            for (auto it = channelPointBalances_.cbegin(); it != channelPointBalances_.cend(); ++it)
                total += it.value();
            topPointsLabel_->setText(QStringLiteral("◉  %1 очков").arg(total));
        }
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
    for (QWidget *widget : QApplication::allWidgets()) {
        if (qobject_cast<QLineEdit *>(widget) || qobject_cast<QScrollBar *>(widget))
            widget->setContextMenuPolicy(Qt::NoContextMenu);
    }
    if (twitchAuth_->isAuthenticated()) {
        if (settingsTwitchLogin_) settingsTwitchLogin_->hide();
        if (settingsConnectTwitch_) settingsConnectTwitch_->hide();
        if (settingsLogoutTwitch_) settingsLogoutTwitch_->show();
        if (settingsTwitchName_) settingsTwitchName_->setText(twitchAuth_->username());
        if (settingsTwitchStatus_) settingsTwitchStatus_->setText(QStringLiteral("АККАУНТ ПОДКЛЮЧЁН"));
    }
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
        auto *gridWrap = new QWidget;
        gridWrap->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Maximum);
        auto *columnsLayout = new QHBoxLayout(gridWrap);
        columnsLayout->setContentsMargins(0, 0, 0, 0);
        columnsLayout->setSpacing(12);
        auto *leftColumnWidget = new QWidget;
        auto *leftColumn = new QVBoxLayout(leftColumnWidget);
        leftColumn->setContentsMargins(0, 0, 0, 0);
        leftColumn->setSpacing(8);
        auto *rightColumnWidget = new QWidget;
        auto *rightColumn = new QVBoxLayout(rightColumnWidget);
        rightColumn->setContentsMargins(0, 0, 0, 0);
        rightColumn->setSpacing(8);
        columnsLayout->addWidget(leftColumnWidget, 1);
        columnsLayout->addWidget(rightColumnWidget, 1);
        const auto makeCard = [](const QString &eyebrow, const QString &description) {
            auto *card = new QFrame;
            card->setObjectName(QStringLiteral("settingCard"));
            auto *box = new QVBoxLayout(card);
            box->setContentsMargins(12, 10, 12, 10);
            box->setSpacing(5);
            card->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Maximum);
            auto *titleLabel = new QLabel(eyebrow);
            titleLabel->setObjectName(QStringLiteral("sectionCaption"));
            auto *hint = new QLabel(description);
            hint->setObjectName(QStringLiteral("mutedText"));
            hint->setWordWrap(true);
            box->addWidget(titleLabel);
            if (!description.isEmpty())
                box->addWidget(hint);
            return card;
        };
        auto *accounts = makeCard(QStringLiteral("АККАУНТЫ"), QStringLiteral("Подключение платформ и управление сохранёнными сессиями."));
        auto *accountBox = qobject_cast<QVBoxLayout *>(accounts->layout());
        auto *twitchRow = new QHBoxLayout;
        settingsTwitchAvatar_ = new QLabel(QStringLiteral("T"));
        settingsTwitchAvatar_->setObjectName(QStringLiteral("accountAvatarLarge"));
        settingsTwitchAvatar_->setFixedSize(52, 52);
        settingsTwitchAvatar_->setAlignment(Qt::AlignCenter);
        auto *twitchInfo = new QVBoxLayout;
        settingsTwitchName_ = new QLabel(QStringLiteral("Аккаунт Twitch не подключён"));
        settingsTwitchName_->setObjectName(QStringLiteral("sectionTitle"));
        settingsTwitchStatus_ = new QLabel(QStringLiteral("АККАУНТ НЕ ПОДКЛЮЧЁН"));
        settingsTwitchStatus_->setObjectName(QStringLiteral("mutedText"));
        twitchInfo->addWidget(settingsTwitchName_);
        twitchInfo->addWidget(settingsTwitchStatus_);
        twitchRow->addWidget(settingsTwitchAvatar_);
        twitchRow->addLayout(twitchInfo, 1);
        accountBox->addLayout(twitchRow);
        settingsTwitchLogin_ = new QLineEdit;
        auto *twitchLogin = settingsTwitchLogin_;
        twitchLogin->setPlaceholderText(QStringLiteral("Логин Twitch"));
        twitchLogin->setText(config_.username());
        accountBox->addWidget(twitchLogin);
        auto *twitchActions = new QHBoxLayout;
        settingsConnectTwitch_ = new QPushButton(QStringLiteral("Подключить"));
        auto *connectTwitch = settingsConnectTwitch_;
        connectTwitch->setObjectName(QStringLiteral("primaryButton"));
        connectTwitch->setIcon(IconFactory::icon(QStringLiteral("login"), QColor("#FFFFFF"), 15));
        settingsLogoutTwitch_ = new QPushButton(QStringLiteral("Выйти"));
        auto *disconnectTwitch = settingsLogoutTwitch_;
        disconnectTwitch->hide();
        disconnectTwitch->setIcon(IconFactory::icon(QStringLiteral("logout"), QColor("#C7B9DD"), 15));
        auto *openData = new QPushButton(QStringLiteral("Папка с данными"));
        openData->setIcon(IconFactory::icon(QStringLiteral("folder"), QColor("#C7B9DD"), 15));
        twitchActions->addWidget(connectTwitch);
        twitchActions->addWidget(disconnectTwitch);
        twitchActions->addWidget(openData);
        accountBox->addLayout(twitchActions);
        connect(connectTwitch, &QPushButton::clicked, this, [this, twitchLogin] {
            if (!twitchLogin->text().trimmed().isEmpty())
                config_.setUsername(twitchLogin->text().trimmed());
            showWelcomeOverlay();
            twitchAuth_->startLogin();
        });
        connect(disconnectTwitch, &QPushButton::clicked, this, [this] {
            farmEngine_->stop();
            farmEngine_->setCredentials(QString(), QString());
            twitchAuth_->logout();
            config_.setUsername(QString());
            if (settingsTwitchName_)
                settingsTwitchName_->setText(QStringLiteral("Аккаунт Twitch не подключён"));
            if (settingsTwitchStatus_)
                settingsTwitchStatus_->setText(QStringLiteral("АККАУНТ НЕ ПОДКЛЮЧЁН"));
            if (accountNameLabel_)
                accountNameLabel_->setText(QStringLiteral("АККАУНТ НЕ ПОДКЛЮЧЁН"));
            if (settingsTwitchLogin_) settingsTwitchLogin_->show();
            if (settingsConnectTwitch_) settingsConnectTwitch_->show();
            if (settingsLogoutTwitch_) settingsLogoutTwitch_->hide();
            if (settingsTwitchAvatar_) { settingsTwitchAvatar_->setPixmap(QPixmap()); settingsTwitchAvatar_->setText(QStringLiteral("T")); }
            if (accountAvatarLabel_) { accountAvatarLabel_->setPixmap(QPixmap()); accountAvatarLabel_->setText(QStringLiteral("T")); }
        });
        connect(openData, &QPushButton::clicked, this, [this] {
            QDesktopServices::openUrl(QUrl::fromLocalFile(config_.directory()));
        });
        auto *kickLabel = new QLabel(QStringLiteral("KICK  ·  Не подключён"));
        kickLabel->setObjectName(QStringLiteral("sectionTitle"));
        auto *kickHint = new QLabel(QStringLiteral("Авторизация и Kick-фарм ещё не перенесены в C++-версию."));
        kickHint->setObjectName(QStringLiteral("mutedText"));
        kickHint->setWordWrap(true);
        accountBox->addSpacing(5);
        accountBox->addWidget(kickLabel);
        accountBox->addWidget(kickHint);
        auto *kickButton = new QPushButton(QStringLiteral("Подключить Kick"));
        kickButton->setEnabled(false);
        kickButton->setToolTip(QStringLiteral("Kick-модуль пока не перенесён."));
        accountBox->addWidget(kickButton);
        leftColumn->addWidget(accounts, 0, Qt::AlignTop);

        auto *actions = makeCard(QStringLiteral("ДЕЙСТВИЯ ФАРМА"), QStringLiteral("Сохраняются локально. Функции станут активны после переноса соответствующих модулей."));
        auto *actionBox = qobject_cast<QVBoxLayout *>(actions->layout());
        const QList<QPair<QString, QString>> optionNames{
            {QStringLiteral("claim_drops"), QStringLiteral("Twitch Drops")},
            {QStringLiteral("watch_streak"), QStringLiteral("Серии просмотров")},
            {QStringLiteral("claim_moments"), QStringLiteral("Моменты")},
            {QStringLiteral("follow_raid"), QStringLiteral("Рейды")},
            {QStringLiteral("make_predictions"), QStringLiteral("Прогнозы")},
            {QStringLiteral("chat"), QStringLiteral("IRC-чат")}
        };
        const QJsonObject savedOptions = config_.options();
        auto *actionGridWidget = new QWidget;
        auto *actionGrid = new QGridLayout(actionGridWidget);
        actionGrid->setContentsMargins(0, 0, 0, 0);
        actionGrid->setHorizontalSpacing(12);
        actionGrid->setVerticalSpacing(5);
        actionGrid->setColumnStretch(0, 1);
        actionGrid->setColumnStretch(1, 1);
        for (int i = 0; i < optionNames.size(); ++i) {
            const auto &entry = optionNames.at(i);
            auto *check = new SwitchCheckBox(entry.second);
            check->setObjectName(QStringLiteral("switchCheck"));
            check->setChecked(savedOptions.value(entry.first).toBool(true));
            optionSwitches_.insert(entry.first, check);
            actionGrid->addWidget(check, i / 2, i % 2);
        }
        actionBox->addWidget(actionGridWidget);
        leftColumn->addWidget(actions, 0, Qt::AlignTop);

        auto *update = makeCard(QStringLiteral("ОБНОВЛЕНИЕ"), QStringLiteral("Проверка и установка новых версий через GitHub Releases."));
        auto *updateBox = qobject_cast<QVBoxLayout *>(update->layout());
        const QString currentVersion = QStringLiteral("v") + QCoreApplication::applicationVersion();
        auto *version = new QLabel(QStringLiteral("Текущая версия: %1").arg(currentVersion));
        version->setObjectName(QStringLiteral("mutedText"));
        updateStatus_ = new QLabel(QStringLiteral("Проверяй обновления вручную."));
        updateStatus_->setObjectName(QStringLiteral("mutedText"));
        updateStatus_->setWordWrap(true);
        updateProgress_ = new QProgressBar;
        updateProgress_->setRange(0, 100);
        updateProgress_->setValue(0);
        updateProgress_->setTextVisible(false);
        updateProgress_->hide();
        updateButton_ = new QPushButton(QStringLiteral("Проверить"));
        updateButton_->setObjectName(QStringLiteral("secondaryButton"));
        updateButton_->setIcon(IconFactory::icon(QStringLiteral("refresh"), QColor("#C7B9DD"), 15));
        updateBox->addWidget(version);
        updateBox->addWidget(updateStatus_);
        updateBox->addWidget(updateProgress_);
        updateBox->addWidget(updateButton_, 0, Qt::AlignLeft);
        connect(updateButton_, &QPushButton::clicked, this, [this] {
            if (!updateDownloadUrl_.isEmpty() && !updateTag_.isEmpty()) {
                downloadUpdate(QUrl(updateDownloadUrl_), updateTag_);
                return;
            }
            checkForUpdates();
        });
        rightColumn->addWidget(update, 0, Qt::AlignTop);

        auto *application = makeCard(QStringLiteral("ПРИЛОЖЕНИЕ"), QStringLiteral("Локальные параметры интерфейса и поведения окна."));
        auto *appBox = qobject_cast<QVBoxLayout *>(application->layout());
        auto *languageRow = new QHBoxLayout;
        auto *languageText = new QLabel(QStringLiteral("Язык интерфейса"));
        languageText->setObjectName(QStringLiteral("mutedText"));
        languageCombo_ = new QComboBox;
        languageCombo_->addItem(QStringLiteral("Русский"), QStringLiteral("ru"));
        languageCombo_->addItem(QStringLiteral("English"), QStringLiteral("en"));
        languageCombo_->setCurrentIndex(0);
        languageRow->addWidget(languageText, 1);
        languageRow->addWidget(languageCombo_);
        appBox->addLayout(languageRow);
        soundSwitch_ = new SwitchCheckBox(QStringLiteral("Звуки интерфейса"));
        soundSwitch_->setObjectName(QStringLiteral("switchCheck"));
        appBox->addWidget(soundSwitch_);
        auto *volumeRow = new QHBoxLayout;
        auto *volumeLabel = new QLabel(QStringLiteral("Громкость"));
        volumeLabel->setObjectName(QStringLiteral("mutedText"));
        volumeSlider_ = new QSlider(Qt::Horizontal);
        volumeSlider_->setRange(0, 100);
        volumeSlider_->setValue(65);
        volumeRow->addWidget(volumeLabel);
        volumeRow->addWidget(volumeSlider_, 1);
        appBox->addLayout(volumeRow);
        const QJsonObject savedApp = config_.appSettings();
        const QList<QPair<QString, QString>> appNames{
            {QStringLiteral("minimize_to_tray"), QStringLiteral("Сворачивать в трей")},
            {QStringLiteral("auto_start_farm"), QStringLiteral("Запускать фарм автоматически")}
        };
        for (const auto &entry : appNames) {
            auto *check = new SwitchCheckBox(entry.second);
            check->setObjectName(QStringLiteral("switchCheck"));
            check->setChecked(savedApp.value(entry.first).toBool(false));
            appSwitches_.insert(entry.first, check);
            appBox->addWidget(check);
        }
        auto *cacheButtons = new QGridLayout;
        const QStringList cacheLabels{QStringLiteral("Кэш аватарок"), QStringLiteral("Кэш валют"), QStringLiteral("Обновить валюты")};
        const QStringList cacheIcons{QStringLiteral("image"), QStringLiteral("trash"), QStringLiteral("palette")};
        for (int i = 0; i < cacheLabels.size(); ++i) {
            auto *button = new QPushButton(cacheLabels.at(i));
            button->setObjectName(QStringLiteral("secondaryButton"));
            button->setIcon(IconFactory::icon(cacheIcons.at(i), QColor("#C7B9DD"), 14));
            button->setEnabled(false);
            button->setToolTip(QStringLiteral("Эта функция ещё не перенесена."));
            cacheButtons->addWidget(button, i / 2, i % 2);
        }
        appBox->addLayout(cacheButtons);
        rightColumn->addWidget(application, 0, Qt::AlignTop);
        leftColumn->addStretch(1);
        rightColumn->addStretch(1);
        auto *save = new QPushButton(QStringLiteral("Сохранить настройки"));
        save->setObjectName(QStringLiteral("primaryButton"));
        save->setIcon(IconFactory::icon(QStringLiteral("save"), QColor("#FFFFFF"), 16));
        connect(save, &QPushButton::clicked, this, &MainWindow::saveSettingsControls);
        auto *settingsContent = new QWidget;
        settingsContent->setObjectName(QStringLiteral("settingsContent"));
        settingsContent->setAttribute(Qt::WA_StyledBackground, true);
        auto *settingsContentLayout = new QVBoxLayout(settingsContent);
        settingsContentLayout->setContentsMargins(0, 0, 4, 12);
        settingsContentLayout->setSpacing(12);
        settingsContentLayout->addWidget(gridWrap);
        settingsContentLayout->addWidget(save);
        settingsContentLayout->addStretch();
        auto *settingsScroll = new QScrollArea;
        settingsScroll->setObjectName(QStringLiteral("settingsScroll"));
        settingsScroll->setWidgetResizable(true);
        settingsScroll->setFrameShape(QFrame::NoFrame);
        settingsScroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
        settingsScroll->setVerticalScrollBarPolicy(Qt::ScrollBarAlwaysOn);
        settingsScroll->setWidget(settingsContent);
        layout->addWidget(settingsScroll, 1);
        refreshSettingsControls();
    }
    if (title == QStringLiteral("Фолловеры")) {
        auto *toolbar = new QHBoxLayout;
        refreshFollowersButton_ = new QPushButton(QStringLiteral("Обновить"));
        refreshFollowersButton_->setObjectName(QStringLiteral("primaryButton"));
        refreshFollowersButton_->setIcon(IconFactory::icon(QStringLiteral("refresh"), QColor("#FFFFFF"), 15));
        followersInput_ = new QLineEdit;
        followersInput_->setPlaceholderText(QStringLiteral("Логин Twitch или Kick"));
        auto *add = new QPushButton(QStringLiteral("+ Добавить"));
        add->setObjectName(QStringLiteral("secondaryButton"));
        add->setIcon(IconFactory::icon(QStringLiteral("plus"), QColor("#C7B9DD"), 15));
        toolbar->addWidget(refreshFollowersButton_);
        toolbar->addWidget(followersInput_, 1);
        toolbar->addWidget(add);
        layout->addLayout(toolbar);
        followersCount_ = new QLabel(QStringLiteral("Найдено подписок: 0"));
        followersCount_->setObjectName(QStringLiteral("mutedText"));
        layout->addWidget(followersCount_);
        followersScroll_ = new QScrollArea;
        auto *scroll = followersScroll_;
        scroll->setObjectName(QStringLiteral("followersScroll"));
        scroll->setWidgetResizable(true);
        scroll->setFrameShape(QFrame::NoFrame);
        followersWrap_ = new QWidget;
        followersWrap_->setObjectName(QStringLiteral("followersWrap"));
        followersWrap_->setAttribute(Qt::WA_StyledBackground, true);
        followersWrap_->setAutoFillBackground(false);
        followersGrid_ = new QGridLayout(followersWrap_);
        followersGrid_->setContentsMargins(0, 0, 4, 8);
        followersGrid_->setHorizontalSpacing(10);
        followersGrid_->setVerticalSpacing(10);
        followersGrid_->setColumnStretch(0, 1);
        followersGrid_->setColumnStretch(1, 1);
        followersGrid_->setColumnStretch(2, 1);
        scroll->setWidget(followersWrap_);
        scroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
        layout->addWidget(scroll, 1);
        followersStatus_ = followersCount_;
        connect(refreshFollowersButton_, &QPushButton::clicked, this, [this] {
            if (!twitchAuth_->isAuthenticated()) {
                followersCount_->setText(QStringLiteral("Подключи Twitch, чтобы загрузить подписки."));
                return;
            }
            followersCount_->setText(QStringLiteral("Загружаю подписки…"));
            twitchApi_->fetchFollowedChannels();
        });
        connect(add, &QPushButton::clicked, this, [this] {
            QString normalized;
            if (!config_.addChannel(followersInput_->text(), &normalized)) {
                followersCount_->setText(QStringLiteral("Некорректный логин или канал уже добавлен."));
                return;
            }
            refreshChannelList();
            followersInput_->clear();
            if (!normalized.startsWith(QStringLiteral("kick:")) && twitchAuth_->isAuthenticated())
                twitchApi_->fetchChannelPoints(normalized);
            followersCount_->setText(QStringLiteral("Канал добавлен · %1").arg(normalized));
            if (twitchAuth_->isAuthenticated())
                twitchApi_->fetchFollowedChannels();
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
    topLayout->addStretch();
    auto *farmPill = new QLabel(QStringLiteral("●  ФАРМ TWITCH"));
    farmPill->setObjectName(QStringLiteral("topPill"));
    topLayout->addWidget(farmPill);
    topPointsLabel_ = new QLabel(QStringLiteral("◉  — очков"));
    topPointsLabel_->setObjectName(QStringLiteral("topMeta"));
    topLayout->addWidget(topPointsLabel_);
    topSessionLabel_ = new QLabel(QStringLiteral("00:00:00"));
    topSessionLabel_->setObjectName(QStringLiteral("topMeta"));
    topLayout->addWidget(topSessionLabel_);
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
    accountAvatarLabel_ = new QLabel(QStringLiteral("T"));
    accountAvatarLabel_->setObjectName(QStringLiteral("accountAvatar"));
    accountAvatarLabel_->setFixedSize(34, 34);
    accountAvatarLabel_->setAlignment(Qt::AlignCenter);
    accountNameLabel_ = new QLabel(QStringLiteral("АККАУНТ НЕ ПОДКЛЮЧЁН"));
    accountNameLabel_->setObjectName(QStringLiteral("accountName"));
    accountLayout->addWidget(accountAvatarLabel_);
    accountLayout->addWidget(accountNameLabel_, 1);
    side->addWidget(account);
    status_ = new QLabel(QStringLiteral("v") + QCoreApplication::applicationVersion());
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
    sessionClock_.start();
    sessionUiTimer_ = new QTimer(this);
    connect(sessionUiTimer_, &QTimer::timeout, this, [this] {
        if (topSessionLabel_) {
            const qint64 seconds = sessionClock_.elapsed() / 1000;
            topSessionLabel_->setText(QStringLiteral("%1:%2:%3")
                .arg(seconds / 3600, 2, 10, QLatin1Char('0'))
                .arg((seconds / 60) % 60, 2, 10, QLatin1Char('0'))
                .arg(seconds % 60, 2, 10, QLatin1Char('0')));
        }
    });
    sessionUiTimer_->start(1000);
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
    welcomeTitle->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Minimum);
    welcomeTitle->setMinimumHeight(welcomeTitle->fontMetrics().lineSpacing() * 2 + 12);
    welcomeLayout->addWidget(welcomeTitle);
    auto *welcomeDescription = new QLabel(QStringLiteral("Подключи Twitch, чтобы использовать Channel Points и автоматический просмотр. Kick и Drops будут доступны после переноса соответствующих модулей."));
    welcomeDescription->setObjectName(QStringLiteral("overlayText"));
    welcomeDescription->setAlignment(Qt::AlignCenter);
    welcomeDescription->setWordWrap(true);
    welcomeDescription->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Minimum);
    welcomeDescription->setMinimumHeight(welcomeDescription->fontMetrics().lineSpacing() * 4 + 16);
    welcomeLayout->addWidget(welcomeDescription);
    welcomeCode_ = new QLabel(QStringLiteral("Нажми «Войти через Twitch»"));
    welcomeCode_->setObjectName(QStringLiteral("welcomeCode"));
    welcomeCode_->setAlignment(Qt::AlignCenter);
    welcomeCode_->setWordWrap(true);
    welcomeCode_->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Minimum);
    welcomeCode_->setContentsMargins(8, 8, 8, 8);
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

bool MainWindow::eventFilter(QObject *watched, QEvent *event)
{
    if (event->type() == QEvent::ChildAdded) {
        auto *childEvent = static_cast<QChildEvent *>(event);
        QObject *child = childEvent->child();
        if (auto *widget = qobject_cast<QWidget *>(child)) {
            if (qobject_cast<QLineEdit *>(widget) || qobject_cast<QScrollBar *>(widget))
                widget->setContextMenuPolicy(Qt::NoContextMenu);
        }
    }
    if (auto *widget = qobject_cast<QWidget *>(watched)) {
        if (qobject_cast<QLineEdit *>(widget) || qobject_cast<QScrollBar *>(widget)) {
            widget->setContextMenuPolicy(Qt::NoContextMenu);
            if (event->type() == QEvent::ContextMenu)
                return true;
        }
    }
    return QMainWindow::eventFilter(watched, event);
}

void MainWindow::scheduleFollowersLayout()
{
    QTimer::singleShot(0, this, [this] {
        QTimer::singleShot(160, this, [this] {
            if (!followersGrid_ || !followersWrap_ || !followersScroll_)
                return;
            QVector<QWidget *> cards;
            while (QLayoutItem *item = followersGrid_->takeAt(0)) {
                if (item->widget())
                    cards.append(item->widget());
                delete item;
            }
            const int columns = followersScroll_->viewport()->width() < 1200 ? 2 : 3;
            for (int column = 0; column < 3; ++column)
                followersGrid_->setColumnStretch(column, column < columns ? 1 : 0);
            for (int i = 0; i < cards.size(); ++i)
                followersGrid_->addWidget(cards.at(i), i / columns, i % columns);
            followersGrid_->invalidate();
            followersGrid_->activate();
            followersWrap_->adjustSize();
        });
    });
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
    scheduleFollowersLayout();
}

void MainWindow::changeEvent(QEvent *event)
{
    QMainWindow::changeEvent(event);
    if (event->type() == QEvent::WindowStateChange)
        scheduleFollowersLayout();
}

void MainWindow::showEvent(QShowEvent *event)
{
    QMainWindow::showEvent(event);
    if (startupActivationDone_)
        return;
    startupActivationDone_ = true;
    QTimer::singleShot(0, this, [this] {
        QScreen *targetScreen = screen();
        if (!targetScreen)
            targetScreen = QGuiApplication::primaryScreen();
        if (targetScreen) {
            const QRect area = targetScreen->availableGeometry();
            move(area.center() - rect().center());
        }
        setWindowFlag(Qt::WindowStaysOnTopHint, true);
        show();
        raise();
        activateWindow();
        QTimer::singleShot(900, this, [this] {
            setWindowFlag(Qt::WindowStaysOnTopHint, false);
            show();
            raise();
            activateWindow();
            scheduleFollowersLayout();
        });
    });
}

void MainWindow::renderFollowers(const QJsonArray &channels)
{
    if (!followersGrid_ || !followersWrap_)
        return;
    while (QLayoutItem *item = followersGrid_->takeAt(0)) {
        if (QWidget *widget = item->widget())
            widget->deleteLater();
        delete item;
    }
    QVector<QJsonObject> sorted;
    for (const QJsonValue &value : channels)
        sorted.append(value.toObject());
    std::sort(sorted.begin(), sorted.end(), [this](const QJsonObject &a, const QJsonObject &b) {
        const bool aa = config_.channels().contains(a.value(QStringLiteral("login")).toString());
        const bool ba = config_.channels().contains(b.value(QStringLiteral("login")).toString());
        if (aa != ba) return !aa;
        const bool al = a.value(QStringLiteral("is_live")).toBool();
        const bool bl = b.value(QStringLiteral("is_live")).toBool();
        if (al != bl) return al;
        return a.value(QStringLiteral("viewer_count")).toInt() > b.value(QStringLiteral("viewer_count")).toInt();
    });
    int rowIndex = 0;
    for (const QJsonObject &profile : sorted) {
        const QString login = profile.value(QStringLiteral("login")).toString().trimmed().toLower();
        if (login.isEmpty()) continue;
        const bool added = config_.channels().contains(login);
        const bool live = profile.value(QStringLiteral("is_live")).toBool();
        const QString display = profile.value(QStringLiteral("display_name")).toString(login);
        const QString game = profile.value(QStringLiteral("game_name")).toString();
        const QString avatarUrl = profile.value(QStringLiteral("profile_image_url")).toString();
        const QDateTime followed = QDateTime::fromString(profile.value(QStringLiteral("followed_at")).toString(), Qt::ISODate);
        auto *card = new QFrame(followersWrap_);
        card->setObjectName(QStringLiteral("followerCard"));
        card->setAttribute(Qt::WA_StyledBackground, true);
        card->setAutoFillBackground(false);
        card->setProperty("added", added);
        auto *row = new QHBoxLayout(card);
        row->setContentsMargins(10, 10, 10, 10);
        row->setSpacing(9);
        auto *avatar = new QLabel(display.left(1).toUpper());
        avatar->setObjectName(QStringLiteral("followerAvatar"));
        avatar->setFixedSize(52, 52);
        avatar->setAlignment(Qt::AlignCenter);
        row->addWidget(avatar);
        auto *details = new QVBoxLayout;
        details->setContentsMargins(0, 2, 0, 2);
        details->setSpacing(4);
        auto *nameRow = new QHBoxLayout;
        auto *name = new QLabel(display);
        name->setObjectName(QStringLiteral("followerName"));
        nameRow->addWidget(name, 1);
        auto *platform = new QLabel(QStringLiteral("TWITCH"));
        platform->setObjectName(QStringLiteral("followerTwitchBadge"));
        nameRow->addWidget(platform);
        if (live) {
            auto *liveBadge = new QLabel(QStringLiteral("● В ЭФИРЕ"));
            liveBadge->setObjectName(QStringLiteral("followerLiveBadge"));
            nameRow->addWidget(liveBadge);
        }
        details->addLayout(nameRow);
        auto *loginLabel = new QLabel(QStringLiteral("@%1").arg(login));
        loginLabel->setObjectName(QStringLiteral("followerLogin"));
        details->addWidget(loginLabel);
        QString meta = QStringLiteral("Twitch");
        if (followed.isValid()) meta += QStringLiteral(" · с %1").arg(followed.toLocalTime().toString(QStringLiteral("dd.MM.yyyy")));
        if (!game.isEmpty()) meta += QStringLiteral(" · %1").arg(game);
        auto *metaLabel = new QLabel(meta);
        metaLabel->setObjectName(QStringLiteral("followerMeta"));
        metaLabel->setWordWrap(true);
        details->addWidget(metaLabel);
        row->addLayout(details, 1);
        auto *addButton = new QPushButton(added ? QStringLiteral("✓ Добавлен") : QStringLiteral("+ Добавить"));
        addButton->setObjectName(added ? QStringLiteral("followerAddedButton") : QStringLiteral("followerAddButton"));
        addButton->setMinimumWidth(92);
        addButton->setEnabled(!added && !farmEngine_->isRunning());
        connect(addButton, &QPushButton::clicked, this, [this, login] {
            QString normalized;
            if (!config_.addChannel(login, &normalized)) return;
            refreshChannelList();
            if (twitchAuth_->isAuthenticated()) twitchApi_->fetchChannelPoints(normalized);
            twitchApi_->fetchFollowedChannels();
        });
        row->addWidget(addButton);
        const int columns = followersScroll_ && followersScroll_->viewport()->width() < 1200 ? 2 : 3;
        followersGrid_->addWidget(card, rowIndex / columns, rowIndex % columns);
        ++rowIndex;
        if (avatarUrl.startsWith(QStringLiteral("https://"))) loadAvatar(avatar, avatarUrl, 52);
    }
    if (followersCount_) followersCount_->setText(QStringLiteral("Найдено подписок: %1").arg(rowIndex));
    if (rowIndex == 0) {
        auto *empty = new QLabel(QStringLiteral("Подписок пока нет. Нажми «Обновить», чтобы загрузить список Twitch."));
        empty->setObjectName(QStringLiteral("mutedText"));
        empty->setWordWrap(true);
        followersGrid_->addWidget(empty, 0, 0, 1, 3);
    }
}

void MainWindow::loadAvatar(QLabel *target, const QString &url, int size)
{
    if (!target || url.isEmpty() || !imageNetwork_)
        return;
    target->setProperty("avatarUrl", url);
    target->setProperty("avatarSize", size);
    const auto applyAvatar = [url](QLabel *label, const QPixmap &source) {
        if (!label || label->property("avatarUrl").toString() != url)
            return;
        const int targetSize = label->property("avatarSize").toInt();
        if (targetSize <= 0)
            return;
        const QPixmap scaled = source.scaled(targetSize, targetSize, Qt::KeepAspectRatioByExpanding, Qt::SmoothTransformation);
        QPixmap circular(targetSize, targetSize);
        circular.fill(Qt::transparent);
        QPainter painter(&circular);
        painter.setRenderHint(QPainter::Antialiasing);
        QPainterPath clip;
        clip.addEllipse(QRectF(0, 0, targetSize, targetSize));
        painter.setClipPath(clip);
        painter.drawPixmap(0, 0, scaled);
        painter.end();
        label->setPixmap(circular);
        label->setText(QString());
    };
    if (avatarSourceCache_.contains(url)) {
        applyAvatar(target, avatarSourceCache_.value(url));
        return;
    }
    const QString cacheDirectory = QDir(QStandardPaths::writableLocation(QStandardPaths::CacheLocation)).filePath(QStringLiteral("avatars"));
    const QString cacheFile = QDir(cacheDirectory).filePath(QString::fromLatin1(QCryptographicHash::hash(url.toUtf8(), QCryptographicHash::Sha256).toHex()) + QStringLiteral(".img"));
    QPixmap diskPixmap;
    if (diskPixmap.load(cacheFile)) {
        avatarSourceCache_.insert(url, diskPixmap);
        applyAvatar(target, diskPixmap);
        return;
    }
    avatarTargets_[url].append(QPointer<QLabel>(target));
    if (avatarRequests_.value(url, false))
        return;
    avatarRequests_.insert(url, true);
    QNetworkRequest request{QUrl(url)};
    request.setRawHeader("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36");
    request.setRawHeader("Referer", "https://www.twitch.tv/");
    request.setRawHeader("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8");
    request.setAttribute(QNetworkRequest::RedirectPolicyAttribute, QNetworkRequest::NoLessSafeRedirectPolicy);
    QNetworkReply *reply = imageNetwork_->get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply, url, cacheDirectory, cacheFile, applyAvatar] {
        const QByteArray bytes = reply->readAll();
        const bool ok = reply->error() == QNetworkReply::NoError;
        reply->deleteLater();
        avatarRequests_.remove(url);
        if (ok) {
            QPixmap source;
            if (source.loadFromData(bytes)) {
                avatarSourceCache_.insert(url, source);
                QDir().mkpath(cacheDirectory);
                QFile cached(cacheFile);
                if (cached.open(QIODevice::WriteOnly))
                    cached.write(bytes);
                const auto targets = avatarTargets_.take(url);
                for (const QPointer<QLabel> &label : targets)
                    if (!label.isNull())
                        applyAvatar(label, source);
                return;
            }
        }
        avatarTargets_.remove(url);
        AppLogger::write(QStringLiteral("WARN"), QStringLiteral("Не удалось загрузить аватар: %1").arg(url));
    });
}

void MainWindow::checkForUpdates()
{
    if (!updateNetwork_ || !updateButton_)
        return;
    updateButton_->setEnabled(false);
    updateButton_->setText(QStringLiteral("Проверка…"));
    updateStatus_->setText(QStringLiteral("Подключение к GitHub Releases…"));
    updateProgress_->hide();
    QNetworkRequest request(QUrl(QStringLiteral("https://api.github.com/repos/gamooda/KICK-FARMING/releases?per_page=100")));
    request.setRawHeader("Accept", "application/vnd.github+json");
    request.setRawHeader("X-GitHub-Api-Version", "2022-11-28");
    request.setRawHeader("User-Agent", "Twitch-Farming-Updater");
    QNetworkReply *reply = updateNetwork_->get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply] {
        const QByteArray payload = reply->readAll();
        const int httpStatus = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const bool ok = reply->error() == QNetworkReply::NoError && httpStatus >= 200 && httpStatus < 300;
        const QString error = reply->errorString();
        reply->deleteLater();
        if (!ok) {
            updateStatus_->setText(QStringLiteral("Ошибка проверки GitHub: %1").arg(error));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        QJsonParseError parseError;
        const QJsonDocument document = QJsonDocument::fromJson(payload, &parseError);
        if (parseError.error != QJsonParseError::NoError || !document.isArray()) {
            updateStatus_->setText(QStringLiteral("GitHub вернул некорректный список релизов."));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        auto parseVersion = [](const QString &tag) -> QVector<int> {
            const QRegularExpression preview(QStringLiteral("^cpp-preview-(\\d+)$"), QRegularExpression::CaseInsensitiveOption);
            const QRegularExpression semantic(QStringLiteral("^v?(\\d+)\\.(\\d+)\\.(\\d+)$"), QRegularExpression::CaseInsensitiveOption);
            const auto previewMatch = preview.match(tag);
            if (previewMatch.hasMatch())
                return {0, 1, previewMatch.captured(1).toInt()};
            const auto semanticMatch = semantic.match(tag);
            if (semanticMatch.hasMatch())
                return {semanticMatch.captured(1).toInt(), semanticMatch.captured(2).toInt(), semanticMatch.captured(3).toInt()};
            return {};
        };
        auto isNewer = [](const QVector<int> &left, const QVector<int> &right) {
            for (int i = 0; i < qMin(left.size(), right.size()); ++i) {
                if (left.at(i) != right.at(i))
                    return left.at(i) > right.at(i);
            }
            return left.size() > right.size();
        };
        const QString currentReleaseTag = QStringLiteral(APP_RELEASE_TAG);
        const QVector<int> taggedCurrentVersion = parseVersion(currentReleaseTag);
        const QVector<int> currentVersion = taggedCurrentVersion.isEmpty()
            ? parseVersion(QCoreApplication::applicationVersion())
            : taggedCurrentVersion;
        QVector<int> latestVersion;
        QString latestTag;
        QString downloadUrl;
        for (const QJsonValue &value : document.array()) {
            const QJsonObject release = value.toObject();
            if (release.value(QStringLiteral("draft")).toBool())
                continue;
            const QString tag = release.value(QStringLiteral("tag_name")).toString();
            const QVector<int> candidateVersion = parseVersion(tag);
            if (candidateVersion.isEmpty() || (!latestVersion.isEmpty() && !isNewer(candidateVersion, latestVersion)))
                continue;
            for (const QJsonValue &assetValue : release.value(QStringLiteral("assets")).toArray()) {
                const QJsonObject asset = assetValue.toObject();
                if (asset.value(QStringLiteral("name")).toString() == QStringLiteral("Twitch-Farming-Cpp-Windows.zip")) {
                    latestVersion = candidateVersion;
                    latestTag = tag;
                    downloadUrl = asset.value(QStringLiteral("browser_download_url")).toString();
                    break;
                }
            }
        }
        const bool sameRelease = !latestTag.isEmpty() && latestTag.compare(currentReleaseTag, Qt::CaseInsensitive) == 0;
        if (latestVersion.isEmpty() || sameRelease || !isNewer(latestVersion, currentVersion) || downloadUrl.isEmpty()) {
            updateDownloadUrl_.clear();
            updateTag_.clear();
            updateStatus_->setText(QStringLiteral("Установлена актуальная версия · v%1").arg(QCoreApplication::applicationVersion()));
            updateButton_->setText(QStringLiteral("Проверить"));
            updateButton_->setIcon(IconFactory::icon(QStringLiteral("refresh"), QColor("#C7B9DD"), 15));
            updateButton_->setEnabled(true);
            return;
        }
        updateDownloadUrl_ = downloadUrl;
        updateTag_ = latestTag;
        updateStatus_->setText(QStringLiteral("Доступна новая версия · %1").arg(latestTag));
        updateButton_->setText(QStringLiteral("Обновить"));
        updateButton_->setIcon(IconFactory::icon(QStringLiteral("download"), QColor("#FFFFFF"), 15));
        updateButton_->setEnabled(true);
    });
}

void MainWindow::downloadUpdate(const QUrl &url, const QString &tag)
{
    if (!url.isValid() || !updateNetwork_)
        return;
    updateButton_->setEnabled(false);
    updateButton_->setText(QStringLiteral("Загрузка…"));
    updateStatus_->setText(QStringLiteral("Скачивание %1…").arg(tag));
    updateProgress_->setValue(0);
    updateProgress_->show();
    QNetworkRequest request(url);
    request.setRawHeader("User-Agent", "Twitch-Farming-Updater");
    request.setAttribute(QNetworkRequest::RedirectPolicyAttribute, QNetworkRequest::NoLessSafeRedirectPolicy);
    QNetworkReply *reply = updateNetwork_->get(request);
    connect(reply, &QNetworkReply::downloadProgress, this, [this](qint64 received, qint64 total) {
        if (total > 0) {
            updateProgress_->setRange(0, 100);
            updateProgress_->setValue(static_cast<int>((received * 100) / total));
            updateStatus_->setText(QStringLiteral("Скачивание обновления · %1%").arg(updateProgress_->value()));
        } else {
            updateProgress_->setRange(0, 0);
            updateStatus_->setText(QStringLiteral("Скачивание обновления…"));
        }
    });
    connect(reply, &QNetworkReply::finished, this, [this, reply, tag] {
        const QByteArray bytes = reply->readAll();
        const bool ok = reply->error() == QNetworkReply::NoError && bytes.size() > 1000000;
        const QString error = reply->errorString();
        reply->deleteLater();
        if (!ok) {
            updateProgress_->hide();
            updateStatus_->setText(QStringLiteral("Не удалось скачать обновление: %1").arg(error));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        const QString tempRoot = QDir(QStandardPaths::writableLocation(QStandardPaths::TempLocation)).filePath(QStringLiteral("TwitchFarmingUpdate-%1").arg(QCoreApplication::applicationPid()));
        QDir(tempRoot).removeRecursively();
        if (!QDir().mkpath(tempRoot)) {
            updateStatus_->setText(QStringLiteral("Не удалось создать временную папку обновления."));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        const QString zipPath = QDir(tempRoot).filePath(QStringLiteral("update.zip"));
        QFile archive(zipPath);
        if (!archive.open(QIODevice::WriteOnly) || archive.write(bytes) != bytes.size()) {
            archive.close();
            updateStatus_->setText(QStringLiteral("Не удалось сохранить архив обновления."));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        archive.close();
        const QString appDirectory = QCoreApplication::applicationDirPath();
        const QString executable = QCoreApplication::applicationFilePath();
        const QString scriptPath = QDir(tempRoot).filePath(QStringLiteral("install-update.ps1"));
        auto psQuote = [](QString value) {
            value.replace(QStringLiteral("'"), QStringLiteral("''"));
            return QStringLiteral("'%1'").arg(value);
        };
        QString script;
        script += QStringLiteral("$ErrorActionPreference = 'Stop'\n");
        script += QStringLiteral("$processId = %1\n").arg(QCoreApplication::applicationPid());
        script += QStringLiteral("$appDir = %1\n").arg(psQuote(QDir::toNativeSeparators(appDirectory)));
        script += QStringLiteral("$zip = %1\n").arg(psQuote(QDir::toNativeSeparators(zipPath)));
        script += QStringLiteral("$stage = %1\n").arg(psQuote(QDir::toNativeSeparators(QDir(tempRoot).filePath(QStringLiteral("stage")))));
        script += QStringLiteral("$exe = %1\n").arg(psQuote(QDir::toNativeSeparators(executable)));
        script += QStringLiteral("Wait-Process -Id $processId\n");
        script += QStringLiteral("Expand-Archive -LiteralPath $zip -DestinationPath $stage -Force\n");
        script += QStringLiteral("Get-ChildItem -LiteralPath $stage -Force | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $appDir -Recurse -Force }\n");
        script += QStringLiteral("Start-Process -FilePath $exe\n");
        script += QStringLiteral("Start-Sleep -Seconds 2\n");
        script += QStringLiteral("Remove-Item -LiteralPath %1 -Recurse -Force -ErrorAction SilentlyContinue\n").arg(psQuote(QDir::toNativeSeparators(tempRoot)));
        QFile installer(scriptPath);
        if (!installer.open(QIODevice::WriteOnly | QIODevice::Text)) {
            updateStatus_->setText(QStringLiteral("Не удалось подготовить установщик обновления."));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        installer.write(script.toUtf8());
        installer.close();
        const bool started = QProcess::startDetached(QStringLiteral("powershell.exe"),
            {QStringLiteral("-NoProfile"), QStringLiteral("-ExecutionPolicy"), QStringLiteral("Bypass"), QStringLiteral("-File"), scriptPath});
        if (!started) {
            updateStatus_->setText(QStringLiteral("Не удалось запустить установщик обновления."));
            updateButton_->setText(QStringLiteral("Повторить"));
            updateButton_->setEnabled(true);
            return;
        }
        updateStatus_->setText(QStringLiteral("Обновление %1 подготовлено. Приложение перезапустится…").arg(tag));
        updateProgress_->setValue(100);
        QTimer::singleShot(400, qApp, &QCoreApplication::quit);
    });
}

void MainWindow::refreshSettingsControls()
{
    const QJsonObject options = config_.options();
    for (auto it = optionSwitches_.begin(); it != optionSwitches_.end(); ++it)
        it.value()->setChecked(options.value(it.key()).toBool(true));
    const QJsonObject app = config_.appSettings();
    for (auto it = appSwitches_.begin(); it != appSwitches_.end(); ++it)
        it.value()->setChecked(app.value(it.key()).toBool(false));
    if (soundSwitch_) soundSwitch_->setChecked(app.value(QStringLiteral("ui_sounds")).toBool(true));
    if (volumeSlider_) volumeSlider_->setValue(app.value(QStringLiteral("ui_sound_volume")).toInt(65));
    if (languageCombo_) {
        const int index = languageCombo_->findData(app.value(QStringLiteral("language")).toString(QStringLiteral("ru")));
        if (index >= 0) languageCombo_->setCurrentIndex(index);
    }
}

void MainWindow::saveSettingsControls()
{
    QJsonObject options;
    for (auto it = optionSwitches_.cbegin(); it != optionSwitches_.cend(); ++it)
        options.insert(it.key(), it.value()->isChecked());
    QJsonObject app;
    for (auto it = appSwitches_.cbegin(); it != appSwitches_.cend(); ++it)
        app.insert(it.key(), it.value()->isChecked());
    app.insert(QStringLiteral("ui_sounds"), soundSwitch_ ? soundSwitch_->isChecked() : true);
    app.insert(QStringLiteral("ui_sound_volume"), volumeSlider_ ? volumeSlider_->value() : 65);
    app.insert(QStringLiteral("language"), languageCombo_ ? languageCombo_->currentData().toString() : QStringLiteral("ru"));
    const bool ok = config_.setOptions(options) && config_.setAppSettings(app);
    AppLogger::write(ok ? QStringLiteral("INFO") : QStringLiteral("ERROR"),
                     ok ? QStringLiteral("Настройки приложения сохранены.") : QStringLiteral("Ошибка сохранения настроек."));
    if (navigation_ && navigation_->currentRow() == 3 && status_)
        status_->setText(ok ? QStringLiteral("● НАСТРОЙКИ СОХРАНЕНЫ") : QStringLiteral("● ОШИБКА СОХРАНЕНИЯ"));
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
        QMainWindow, #appRoot, #pages, #settingsContent, #followersWrap { background:#0D0D11; }
        QScrollArea, QScrollArea::viewport { background:transparent; border:0; }
        QWidget#followersWrap, QWidget#settingsContent { background:#0D0D11; }
        QLabel { background:transparent; border:0; }
        #topbar { background:#0D0D11; border-bottom:1px solid #22222E; }
        #globalSearch { background:#191725; border:1px solid #514071; border-radius:15px; padding:6px 12px; color:#EEE8FA; }
        #globalSearch:focus { border-color:#A36BFF; }
        #topPill { color:#75DDB2; background:#1B2928; border:1px solid #315747; border-radius:10px; padding:5px 9px; font-size:8pt; font-weight:800; }
        #topMeta { color:#BDB5CC; font-size:8pt; padding:4px; }
        #sidebar { background:#121217; border-right:1px solid #22222E; }
        #brandIcon { background:#914DE8; border:0; border-radius:14px; }
        #brand { color:#F5F1FF; font-size:14pt; font-weight:900; letter-spacing:1px; padding:2px 0 8px; }
        #navigation { background:transparent; border:0; outline:0; }
        #navigation::item { min-height:43px; padding:0 12px; margin:2px 0; border-radius:9px; color:#AFA9C0; }
        #navigation::item:hover { background:#211D31; color:white; }
        #navigation::item:selected { background:#392653; border:1px solid #63458C; color:#E9DBFF; }
        #accountFooter { background:#16161E; border:1px solid #22222E; border-radius:9px; }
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
        #settingCard { background:#16161E; border:1px solid #22222E; border-radius:10px; }
        #mutedText { color:#AAA2B9; padding:2px 1px; }
        #sectionTitle { color:#F2EDFF; font-size:10pt; font-weight:800; padding:2px; }
        #accountAvatarLarge { background:#8A4DE8; color:white; border-radius:26px; font-size:18pt; font-weight:900; }
        QCheckBox#switchCheck { spacing:10px; color:#D9D2E5; padding:5px 2px; }
        QCheckBox#switchCheck::indicator { width:0px; height:0px; border:0; }
        #followersScroll, #settingsScroll { background:transparent; border:0; }
        QFrame#followerCard { background-color:#1B1A24; border:1px solid #302B3A; border-radius:10px; }
        #followerCard QWidget, #followerCard QLabel { background-color:transparent; }
        #followerCard[added="true"] { border-color:#3E624F; }
        QLabel#followerAvatar { background-color:#302342; color:#E7D7FF; border:1px solid #594176; border-radius:26px; font-size:16pt; font-weight:800; }
        #followerName { color:#F5F0FF; font-size:10pt; font-weight:800; padding:2px 1px; }
        #followerLogin { color:#A69BB9; font-size:8pt; padding:1px; }
        #followerMeta { color:#BDB4CB; font-size:8pt; padding:2px 1px; }
        #followerTwitchBadge { background:#39265A; color:#CDAEFF; border-radius:5px; padding:3px 5px; font-size:7pt; font-weight:900; }
        #followerLiveBadge { background:#49232B; color:#FF9AA5; border-radius:5px; padding:3px 5px; font-size:7pt; font-weight:900; }
        QPushButton#followerAddButton { background:#39265A; color:#E5D5FF; border:1px solid #68499A; padding:6px 8px; }
        QPushButton#followerAddedButton { background:#1C3329; color:#8DDEB3; border:1px solid #315D47; padding:6px 8px; }
        #overlayTitle { color:#F5F0FF; font-size:17pt; font-weight:900; padding:10px 14px; margin:3px 0; }
        #overlayText { color:#AAA2B9; font-size:9pt; padding:8px 12px; margin:2px 0; }
        #welcomeCode { color:#D8C1FF; background:#100E19; border:1px solid #45365E; border-radius:9px; padding:14px 16px; margin:4px 0; font-family:Consolas; font-size:12pt; font-weight:900; letter-spacing:2px; }
        QProgressBar { background:#100E19; border:0; border-radius:3px; max-height:5px; }
        QProgressBar::chunk { background:#9856F0; border-radius:3px; }
        QScrollArea#settingsScroll QScrollBar:vertical { background:#100F17; width:8px; margin:2px 1px; border-radius:4px; }
        QScrollArea#settingsScroll QScrollBar::handle:vertical { background:#494353; min-height:32px; border-radius:4px; }
        QScrollArea#settingsScroll QScrollBar::handle:vertical:hover { background:#655A76; }
        QScrollArea#settingsScroll QScrollBar::add-line:vertical, QScrollArea#settingsScroll QScrollBar::sub-line:vertical { height:0; }
        QScrollArea#settingsScroll QScrollBar::add-page:vertical, QScrollArea#settingsScroll QScrollBar::sub-page:vertical { background:transparent; }
        QScrollBar:vertical { background:transparent; width:8px; margin:2px; }
        QScrollBar::handle:vertical { background:#51475C; min-height:28px; border-radius:4px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; height:0; }
    )"));
}
