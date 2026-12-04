#include "credentialstore.h"

#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QSaveFile>
#include <QStandardPaths>

#ifdef Q_OS_WIN
#include <windows.h>
#include <wincrypt.h>
#endif

QString CredentialStore::filePath()
{
    QString root = qEnvironmentVariable("APPDATA");
    if (root.isEmpty())
        root = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
    QDir directory(QDir::cleanPath(root + QStringLiteral("/Twitch Farming C++")));
    if (!directory.exists())
        directory.mkpath(QStringLiteral("."));
    return directory.filePath(QStringLiteral("credentials.dat"));
}

bool CredentialStore::save(const QJsonObject &credentials)
{
    const QByteArray plain = QJsonDocument(credentials).toJson(QJsonDocument::Compact);
    QByteArray protectedData;

#ifdef Q_OS_WIN
    DATA_BLOB input;
    input.cbData = static_cast<DWORD>(plain.size());
    input.pbData = reinterpret_cast<BYTE *>(const_cast<char *>(plain.constData()));
    DATA_BLOB output{};
    if (!CryptProtectData(&input, L"Twitch Farming C++", nullptr, nullptr, nullptr, CRYPTPROTECT_UI_FORBIDDEN, &output))
        return false;
    protectedData = QByteArray(reinterpret_cast<const char *>(output.pbData), static_cast<qsizetype>(output.cbData));
    LocalFree(output.pbData);
#else
    protectedData = plain.toBase64();
#endif

    QSaveFile file(filePath());
    if (!file.open(QIODevice::WriteOnly))
        return false;
    if (file.write(protectedData) != protectedData.size()) {
        file.cancelWriting();
        return false;
    }
    return file.commit();
}

QJsonObject CredentialStore::load()
{
    QFile file(filePath());
    if (!file.open(QIODevice::ReadOnly))
        return {};

    const QByteArray stored = file.readAll();
    file.close();
    QByteArray plain;

#ifdef Q_OS_WIN
    DATA_BLOB input;
    input.cbData = static_cast<DWORD>(stored.size());
    input.pbData = reinterpret_cast<BYTE *>(const_cast<char *>(stored.constData()));
    DATA_BLOB output{};
    if (!CryptUnprotectData(&input, nullptr, nullptr, nullptr, nullptr, CRYPTPROTECT_UI_FORBIDDEN, &output))
        return {};
    plain = QByteArray(reinterpret_cast<const char *>(output.pbData), static_cast<qsizetype>(output.cbData));
    LocalFree(output.pbData);
#else
    plain = QByteArray::fromBase64(stored);
#endif

    const QJsonDocument document = QJsonDocument::fromJson(plain);
    return document.isObject() ? document.object() : QJsonObject{};
}

bool CredentialStore::clear()
{
    QFile file(filePath());
    if (!file.exists())
        return true;
    return file.remove();
}
