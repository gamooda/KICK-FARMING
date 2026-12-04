#pragma once

#include <QMainWindow>

class QLabel;
class QListWidget;
class QStackedWidget;
class QTimer;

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
};
