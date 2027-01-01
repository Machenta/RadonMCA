#include "Spectrum.h"
#include <QtTest/QTest>
#include <numeric>

class SpectrumTest : public QObject {
    Q_OBJECT
private slots:
    void channelLimits()
    {
        Spectrum s;
        for (int channel : {-1,0,1,1023,1024}) s.record(channel);
        QCOMPARE(s.total,2);
        QCOMPARE(s.bins[1],1);
        QCOMPARE(s.bins[1023],1);
    }

    void linearBackground()
    {
        Spectrum s;
        for (int i=0; i<1024; ++i) s.bins[i]=3*i+2;
        s.bins[490]+=350;
        s.bins[631]+=510;
        QCOMPARE(s.analyze(regions[0]).net(),350);
        QCOMPARE(s.analyze(regions[1]).net(),510);
    }

    void mockExport()
    {
        for (bool sample : {false,true}) {
            Spectrum s;
            MockDetector mock(sample);
            mock.advance(s,1);
            mock.advance(s,600);
            QCOMPARE(s.seconds,601.);
            QVERIFY(s.total>0);
            QCOMPARE(s.total,std::accumulate(s.bins.begin(),s.bins.end(),qint64{0}));
            const auto lines=s.csv("Mock","test").split('\n');
            QCOMPARE(lines[2],"Total counts of samples: "+QString::number(s.total));
            QCOMPARE(lines[5],QString("Elapsed time: 601.000"));
            QCOMPARE(lines.size(),1032);
            for (int i=0;i<1024;++i)
                QCOMPARE(lines[i+7],QString::number(s.bins[i]));
        }
    }
};

QTEST_APPLESS_MAIN(SpectrumTest)
#include "SpectrumTest.moc"
