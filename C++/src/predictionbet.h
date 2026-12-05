#pragma once

#include <QJsonArray>
#include <QJsonObject>
#include <QString>

struct PredictionDecision
{
    bool valid = false;
    int outcomeIndex = -1;
    QString outcomeId;
    QString outcomeTitle;
    int amount = 0;
    QString reason;
};

class PredictionBet final
{
public:
    static PredictionDecision calculate(const QJsonArray &outcomes, const QJsonObject &settings, int balance);
    static bool selfTest(QString *error = nullptr);
};
