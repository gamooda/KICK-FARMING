#include "applogger.h"

#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QMutex>
#include <QMutexLocker>
#include <QStandardPaths>
#include <QTextStream>

namespace {
QMutex logMutex;
}

QString AppLogger::logFilePath()
{
    QString root = qEnvironmentVariable("APPDATA");
    if (root.isEmpty())
        root = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
    QDir directory(QDir::cleanPath(root + QStringLiteral("/Twitch Farming C++/logs")));
    if (!directory.exists())
        directory.mkpath(QStringLiteral("."));
    return directory.filePath(QStringLiteral("TwitchFarmingCpp.log"));
}

void AppLogger::write(const QString &level, const QString &message)
{
    QMutexLocker locker(&logMutex);
    QFile file(logFilePath());
    if (!file.open(QIODevice::WriteOnly | QIODevice::Append | QIODevice::Text))
        return;

    QTextStream stream(&file);
    stream.setEncoding(QStringConverter::Utf8);
    stream << QDateTime::currentDateTime().toString(QStringLiteral("yyyy-MM-dd HH:mm:ss.zzz"))
           << QStringLiteral(" [") << level.toUpper() << QStringLiteral("] ")
           << message << Qt::endl;
}
