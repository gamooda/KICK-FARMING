#pragma once

#include <QJsonObject>
#include <QString>
#include <QStringList>

class AppConfig final
{
public:
    AppConfig();

    bool load();
    bool save() const;

    QString directory() const;
    QString username() const;
    void setUsername(const QString &username);

    QStringList channels() const;
    bool addChannel(const QString &value, QString *normalized = nullptr);
    bool removeChannel(const QString &value);
    bool setChannels(const QStringList &channels);

    QJsonObject options() const;
    QJsonObject betSettings() const;
    QJsonObject appSettings() const;
    QJsonObject customPresets() const;
    QString selectedPreset() const;
    bool setOptions(const QJsonObject &options);
    bool setAppSettings(const QJsonObject &settings);
    bool setBetSettings(const QJsonObject &settings);
    bool setCustomPresets(const QJsonObject &presets);
    bool setSelectedPreset(const QString &name);

    static QString normalizeChannel(const QString &value);

private:
    QJsonObject defaults() const;
    QString directory_;
    QString filePath_;
    QJsonObject data_;
};
