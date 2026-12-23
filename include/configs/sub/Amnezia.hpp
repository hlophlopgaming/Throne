#pragma once
#include <QCoreApplication>
#include <QCryptographicHash>
#include <QJsonDocument>
#include <QJsonObject>
#include <QProcess>

namespace Amnezia {
inline QString reference(const QString &key) {
    return "amnezia-premium://" + QCryptographicHash::hash(key.toUtf8(), QCryptographicHash::Sha256).toHex();
}

inline QJsonObject request(const QString &ref, QJsonObject data, QString &error) {
    data["account"] = ref.mid(QStringLiteral("amnezia-premium://").size());
    QProcess process;
    process.start("/usr/bin/python3", {"-I", "-B", QCoreApplication::applicationDirPath() + "/amnezia/provider.py"});
    if (process.waitForStarted()) {
        process.write(QJsonDocument(data).toJson(QJsonDocument::Compact));
        process.closeWriteChannel();
        if (process.waitForFinished(55000) && process.exitCode() == 0) {
            auto result = QJsonDocument::fromJson(process.readAllStandardOutput()).object();
            if (!result.isEmpty()) {
                if (result.contains("error")) error = "Amnezia Premium: " + result["error"].toString();
                return result;
            }
        }
    }
    error = "Amnezia Premium: provider unavailable or timed out. Check Python 3 and python-cryptography.";
    return {};
}
}
