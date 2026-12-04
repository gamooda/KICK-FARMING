#pragma once

#include <QString>

class AppLogger final
{
public:
    static void write(const QString &level, const QString &message);
    static QString logFilePath();
};
