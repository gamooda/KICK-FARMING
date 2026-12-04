#include "mainwindow.h"

#include <QApplication>
#include <QFont>
#include <QFontDatabase>
#include <QPalette>
#include <QStyleFactory>

int main(int argc, char *argv[])
{
    QApplication application(argc, argv);
    QCoreApplication::setApplicationName("Twitch Farming");
    QCoreApplication::setOrganizationName("Gamooda");
    QCoreApplication::setApplicationVersion("0.1.0-cpp");

    QFont font("Segoe UI", 9);
    application.setFont(font);
    application.setStyle(QStyleFactory::create("Fusion"));

    MainWindow window;
    window.show();
    return application.exec();
}
