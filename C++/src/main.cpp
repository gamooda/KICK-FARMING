#include "mainwindow.h"

#include <QApplication>
#include <QFont>
#include <QStyleFactory>

int main(int argc, char *argv[])
{
    QApplication application(argc, argv);
    QCoreApplication::setApplicationName("Twitch Farming");
    QCoreApplication::setOrganizationName("Gamooda");
#ifndef APP_VERSION
#define APP_VERSION "0.1.0"
#endif
#ifndef APP_RELEASE_TAG
#define APP_RELEASE_TAG "unknown"
#endif
#ifndef APP_COMMIT_SHA
#define APP_COMMIT_SHA "unknown"
#endif
    QCoreApplication::setApplicationVersion(APP_VERSION);

    QFont font("Segoe UI", 9);
    application.setFont(font);
    application.setStyle(QStyleFactory::create("Fusion"));

    MainWindow window;
    window.show();

    if (application.arguments().contains(QStringLiteral("--smoke-test"))) {
        application.processEvents();
        return 0;
    }

    return application.exec();
}
