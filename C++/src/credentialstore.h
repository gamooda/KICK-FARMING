#pragma once

#include <QJsonObject>
#include <QString>

class CredentialStore final
{
public:
    static bool save(const QJsonObject &credentials);
    static QJsonObject load();
    static bool clear();
    static QString filePath();
};
