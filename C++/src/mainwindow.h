#pragma once

#include <QMainWindow>
#include <QString>

class QLabel;
class QListWidget;
class QStackedWidget;
class QTimer;
class QPushButton;
class TwitchAuthManager;

class MainWindow final : public QMainWindow
{
    Q_OBJECT

public:
    explicit MainWindow(QWidget *parent = nullptr);

private:
    void buildInterface();
    void applyTheme();
    QWidget *createPage(const QString &title, const QString &description);

    QListWidget *navigation_ = nullptr;
    QStackedWidget *pages_ = nullptr;
    QLabel *status_ = nullptr;
    QTimer *animationTimer_ = nullptr;
    int animationFrame_ = 0;
    TwitchAuthManager *twitchAuth_ = nullptr;
    QLabel *authStatus_ = nullptr;
    QLabel *authCode_ = nullptr;
    QPushButton *authButton_ = nullptr;
    QPushButton *browserButton_ = nullptr;
    QString verificationUrl_;
};
