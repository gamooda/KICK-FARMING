#include "mainwindow.h"

#include <QFrame>
#include <QHBoxLayout>
#include <QLabel>
#include <QListWidget>
#include <QListWidgetItem>
#include <QPainter>
#include <QStackedWidget>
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
    buildInterface();
    applyTheme();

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
