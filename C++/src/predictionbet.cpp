#include "predictionbet.h"

#include <QJsonValue>
#include <QRandomGenerator>
#include <QStringList>
#include <QtMath>

namespace {
struct OutcomeMetrics
{
    QString id;
    QString title;
    double users = 0.0;
    double points = 0.0;
    double topPoints = 0.0;
    double percentageUsers = 0.0;
    double odds = 0.0;
    double oddsPercentage = 0.0;
};

double numberValue(const QJsonObject &object, const QStringList &keys, double fallback = 0.0)
{
    for (const QString &key : keys) {
        const QJsonValue value = object.value(key);
        if (value.isDouble())
            return value.toDouble();
        if (value.isString()) {
            bool ok = false;
            const double parsed = value.toString().toDouble(&ok);
            if (ok)
                return parsed;
        }
    }
    return fallback;
}

QString stringValue(const QJsonObject &object, const QStringList &keys)
{
    for (const QString &key : keys) {
        const QString value = object.value(key).toString();
        if (!value.isEmpty())
            return value;
    }
    return {};
}

double metricValue(const OutcomeMetrics &outcome, const QString &key)
{
    if (key == QStringLiteral("PERCENTAGE_USERS") || key == QStringLiteral("percentage_users"))
        return outcome.percentageUsers;
    if (key == QStringLiteral("ODDS") || key == QStringLiteral("odds"))
        return outcome.odds;
    if (key == QStringLiteral("ODDS_PERCENTAGE") || key == QStringLiteral("odds_percentage"))
        return outcome.oddsPercentage;
    if (key == QStringLiteral("TOP_POINTS") || key == QStringLiteral("top_points"))
        return outcome.topPoints;
    if (key == QStringLiteral("TOTAL_USERS") || key == QStringLiteral("total_users"))
        return outcome.users;
    if (key == QStringLiteral("TOTAL_POINTS") || key == QStringLiteral("total_points"))
        return outcome.points;
    return 0.0;
}

bool conditionMatches(double actual, const QString &condition, double expected)
{
    if (condition == QStringLiteral("GT")) return actual > expected;
    if (condition == QStringLiteral("LT")) return actual < expected;
    if (condition == QStringLiteral("GTE")) return actual >= expected;
    if (condition == QStringLiteral("LTE")) return actual <= expected;
    return false;
}

QJsonArray testOutcomes()
{
    return QJsonArray{
        QJsonObject{
            {QStringLiteral("id"), QStringLiteral("outcome-a")},
            {QStringLiteral("title"), QStringLiteral("A")},
            {QStringLiteral("color"), QStringLiteral("BLUE")},
            {QStringLiteral("totalUsers"), 70},
            {QStringLiteral("totalPoints"), 7000},
            {QStringLiteral("topPredictors"), QJsonArray{QJsonObject{{QStringLiteral("points"), 4500}}}}
        },
        QJsonObject{
            {QStringLiteral("id"), QStringLiteral("outcome-b")},
            {QStringLiteral("title"), QStringLiteral("B")},
            {QStringLiteral("color"), QStringLiteral("PINK")},
            {QStringLiteral("totalUsers"), 30},
            {QStringLiteral("totalPoints"), 3000},
            {QStringLiteral("topPredictors"), QJsonArray{QJsonObject{{QStringLiteral("points"), 1000}}}}
        }
    };
}

QJsonObject testSettings(const QString &strategy)
{
    return {
        {QStringLiteral("strategy"), strategy},
        {QStringLiteral("percentage"), 5},
        {QStringLiteral("percentage_gap"), 20},
        {QStringLiteral("max_points"), 50000},
        {QStringLiteral("minimum_points"), 0},
        {QStringLiteral("stealth_mode"), false},
        {QStringLiteral("filter_enabled"), false},
        {QStringLiteral("filter_by"), QStringLiteral("TOTAL_USERS")},
        {QStringLiteral("filter_condition"), QStringLiteral("GT")},
        {QStringLiteral("filter_value"), 200}
    };
}
}

PredictionDecision PredictionBet::calculate(const QJsonArray &sourceOutcomes, const QJsonObject &settings, int balance)
{
    PredictionDecision decision;
    if (sourceOutcomes.size() < 2) {
        decision.reason = QStringLiteral("В прогнозе меньше двух вариантов.");
        return decision;
    }

    const int minimumBalance = qMax(0, settings.value(QStringLiteral("minimum_points")).toInt(0));
    if (balance <= minimumBalance) {
        decision.reason = QStringLiteral("Баланс не превышает минимальный порог ставок.");
        return decision;
    }

    QList<OutcomeMetrics> outcomes;
    outcomes.reserve(sourceOutcomes.size());
    double totalUsers = 0.0;
    double totalPoints = 0.0;

    for (const QJsonValue &value : sourceOutcomes) {
        const QJsonObject object = value.toObject();
        OutcomeMetrics item;
        item.id = stringValue(object, {QStringLiteral("id")});
        item.title = stringValue(object, {QStringLiteral("title")});
        item.users = qMax(0.0, numberValue(object, {QStringLiteral("totalUsers"), QStringLiteral("total_users")}));
        item.points = qMax(0.0, numberValue(object, {QStringLiteral("totalPoints"), QStringLiteral("total_points")}));

        QJsonArray predictors = object.value(QStringLiteral("topPredictors")).toArray();
        if (predictors.isEmpty())
            predictors = object.value(QStringLiteral("top_predictors")).toArray();
        for (const QJsonValue &predictorValue : predictors) {
            const QJsonObject predictor = predictorValue.toObject();
            item.topPoints = qMax(item.topPoints, numberValue(predictor, {
                QStringLiteral("points"),
                QStringLiteral("channelPointsUsed"),
                QStringLiteral("pointsUsed"),
                QStringLiteral("channel_points_used")
            }));
        }

        totalUsers += item.users;
        totalPoints += item.points;
        outcomes.append(item);
    }

    if (totalUsers > 0.0 && totalPoints > 0.0) {
        for (OutcomeMetrics &item : outcomes) {
            item.percentageUsers = 100.0 * item.users / totalUsers;
            item.odds = item.points > 0.0 ? totalPoints / item.points : 0.0;
            item.oddsPercentage = item.odds > 0.0 ? 100.0 / item.odds : 0.0;
        }
    }

    const QString strategy = settings.value(QStringLiteral("strategy")).toString(QStringLiteral("SMART")).toUpper();
    QString selectionMetric;
    int forcedIndex = -1;

    if (strategy == QStringLiteral("MOST_VOTED")) {
        selectionMetric = QStringLiteral("TOTAL_USERS");
    } else if (strategy == QStringLiteral("HIGH_ODDS")) {
        selectionMetric = QStringLiteral("ODDS");
    } else if (strategy == QStringLiteral("PERCENTAGE")) {
        selectionMetric = QStringLiteral("ODDS_PERCENTAGE");
    } else if (strategy == QStringLiteral("SMART_MONEY")) {
        selectionMetric = QStringLiteral("TOP_POINTS");
    } else if (strategy == QStringLiteral("NUMBER_1")) {
        forcedIndex = 0;
    } else if (strategy == QStringLiteral("NUMBER_2")) {
        forcedIndex = 1;
    } else if (strategy == QStringLiteral("NUMBER_3")) {
        forcedIndex = 2;
    } else if (strategy == QStringLiteral("NUMBER_4")) {
        forcedIndex = 3;
    } else if (strategy == QStringLiteral("NUMBER_5")) {
        forcedIndex = 4;
    } else if (strategy == QStringLiteral("NUMBER_6")) {
        forcedIndex = 5;
    } else if (strategy == QStringLiteral("NUMBER_7")) {
        forcedIndex = 6;
    } else if (strategy == QStringLiteral("NUMBER_8")) {
        forcedIndex = 7;
    } else {
        const double gap = outcomes.size() >= 2
            ? qAbs(outcomes.at(0).percentageUsers - outcomes.at(1).percentageUsers)
            : 100.0;
        selectionMetric = gap < settings.value(QStringLiteral("percentage_gap")).toDouble(20.0)
            ? QStringLiteral("ODDS")
            : QStringLiteral("TOTAL_USERS");
    }

    int selected = forcedIndex;
    if (selected < 0) {
        selected = 0;
        for (int index = 1; index < outcomes.size(); ++index) {
            if (metricValue(outcomes.at(index), selectionMetric) > metricValue(outcomes.at(selected), selectionMetric))
                selected = index;
        }
    } else if (selected >= outcomes.size()) {
        selected = 0;
    }

    const OutcomeMetrics &chosen = outcomes.at(selected);
    if (chosen.id.isEmpty()) {
        decision.reason = QStringLiteral("У выбранного варианта отсутствует ID.");
        return decision;
    }

    if (settings.value(QStringLiteral("filter_enabled")).toBool(false)) {
        const QString filterBy = settings.value(QStringLiteral("filter_by")).toString(QStringLiteral("TOTAL_USERS")).toUpper();
        const QString filterCondition = settings.value(QStringLiteral("filter_condition")).toString(QStringLiteral("GT")).toUpper();
        const double filterValue = settings.value(QStringLiteral("filter_value")).toDouble(200.0);
        double compared = 0.0;

        if (filterBy == QStringLiteral("TOTAL_USERS")) {
            compared = totalUsers;
        } else if (filterBy == QStringLiteral("TOTAL_POINTS")) {
            compared = totalPoints;
        } else if (filterBy == QStringLiteral("DECISION_USERS")) {
            compared = chosen.users;
        } else if (filterBy == QStringLiteral("DECISION_POINTS")) {
            compared = chosen.points;
        } else {
            compared = metricValue(chosen, filterBy);
        }

        if (!conditionMatches(compared, filterCondition, filterValue)) {
            decision.reason = QStringLiteral("Ставка пропущена фильтром: %1 = %2").arg(filterBy).arg(compared);
            return decision;
        }
    }

    const double percentage = qBound(0.0, settings.value(QStringLiteral("percentage")).toDouble(5.0), 100.0);
    const int maxPoints = qBound(0, settings.value(QStringLiteral("max_points")).toInt(50000), 250000);
    int amount = qMin(static_cast<int>(balance * percentage / 100.0), maxPoints);

    if (settings.value(QStringLiteral("stealth_mode")).toBool(false) && amount >= chosen.topPoints && chosen.topPoints > 0.0) {
        const int reduction = QRandomGenerator::global()->bounded(1, 6);
        amount = qMax(0, static_cast<int>(chosen.topPoints) - reduction);
    }

    if (amount < 10) {
        decision.reason = QStringLiteral("Сумма ставки меньше минимальных 10 очков.");
        return decision;
    }

    decision.valid = true;
    decision.outcomeIndex = selected;
    decision.outcomeId = chosen.id;
    decision.outcomeTitle = chosen.title;
    decision.amount = amount;
    return decision;
}

bool PredictionBet::selfTest(QString *error)
{
    const QJsonArray outcomes = testOutcomes();
    const auto verify = [error](bool condition, const QString &message) {
        if (condition)
            return true;
        if (error)
            *error = message;
        return false;
    };

    const PredictionDecision mostVoted = calculate(outcomes, testSettings(QStringLiteral("MOST_VOTED")), 10000);
    if (!verify(mostVoted.valid && mostVoted.outcomeId == QStringLiteral("outcome-a") && mostVoted.amount == 500, QStringLiteral("MOST_VOTED test failed.")))
        return false;

    const PredictionDecision highOdds = calculate(outcomes, testSettings(QStringLiteral("HIGH_ODDS")), 10000);
    if (!verify(highOdds.valid && highOdds.outcomeId == QStringLiteral("outcome-b"), QStringLiteral("HIGH_ODDS test failed.")))
        return false;

    const PredictionDecision percentage = calculate(outcomes, testSettings(QStringLiteral("PERCENTAGE")), 10000);
    if (!verify(percentage.valid && percentage.outcomeId == QStringLiteral("outcome-a"), QStringLiteral("PERCENTAGE test failed.")))
        return false;

    const PredictionDecision smartMoney = calculate(outcomes, testSettings(QStringLiteral("SMART_MONEY")), 10000);
    if (!verify(smartMoney.valid && smartMoney.outcomeId == QStringLiteral("outcome-a"), QStringLiteral("SMART_MONEY test failed.")))
        return false;

    const PredictionDecision numberTwo = calculate(outcomes, testSettings(QStringLiteral("NUMBER_2")), 10000);
    if (!verify(numberTwo.valid && numberTwo.outcomeId == QStringLiteral("outcome-b"), QStringLiteral("NUMBER_2 test failed.")))
        return false;

    QJsonObject smartSettings = testSettings(QStringLiteral("SMART"));
    smartSettings.insert(QStringLiteral("percentage_gap"), 50);
    const PredictionDecision smart = calculate(outcomes, smartSettings, 10000);
    if (!verify(smart.valid && smart.outcomeId == QStringLiteral("outcome-b"), QStringLiteral("SMART strategy test failed.")))
        return false;

    QJsonObject filteredSettings = testSettings(QStringLiteral("MOST_VOTED"));
    filteredSettings.insert(QStringLiteral("filter_enabled"), true);
    filteredSettings.insert(QStringLiteral("filter_value"), 200);
    const PredictionDecision filtered = calculate(outcomes, filteredSettings, 10000);
    if (!verify(!filtered.valid && filtered.reason.contains(QStringLiteral("фильтром")), QStringLiteral("Prediction filter test failed.")))
        return false;

    return true;
}
