#include "AnalysisWindow.h"
#include "Metrics.h"
#include <QComboBox>
#include <QTabBar>
#include <QTemporaryDir>
#include <QtTest/QTest>

class AnalysisTest : public QObject {
    Q_OBJECT
private slots:
    void reloadAndAccumulate()
    {
        QTemporaryDir folder;
        QVERIFY(folder.isValid());
        Metrics metrics;
        Spectrum s;
        s.record(490);
        AnalysisWindow window(&metrics,nullptr,&s,"Mock");
        auto files=window.findChild<QComboBox*>();
        auto summary=window.findChild<QLabel*>("summary");
        auto tabs=window.findChild<QTabBar*>();
        QVERIFY(files && summary && tabs);
        window.loadDirectory(folder.path());
        QCOMPARE(files->count(),1);
        for (int n=0;n<3;++n) {
            QFile file(folder.filePath(QString::number(n)+".csv"));
            QVERIFY(file.open(QFile::WriteOnly));
            file.write(n==0?QByteArray("1\n"):s.csv("Mock","test").toUtf8());
        }
        for (int i=0;i<2;++i) {
            window.loadDirectory(folder.path());
            QCOMPARE(files->count(),2);
            tabs->setCurrentIndex(1);
            QVERIFY(summary->text().contains("2 counts"));
            tabs->setCurrentIndex(0);
            files->setCurrentIndex(1);
            QVERIFY(summary->text().contains("1 counts"));
        }
    }
};
QTEST_MAIN(AnalysisTest)
#include "AnalysisTest.moc"
