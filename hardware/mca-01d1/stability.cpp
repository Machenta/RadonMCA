// Fast host checks. Keep assertions active in release builds.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "range.hpp"
#include <cassert>
#include <random>

int main() {
    static mca::Analyzer a;
    auto feed = [](int code, int count) {
        while (count--) a.feed(static_cast<uint16_t>(code));
    };
    mca::Config cfg;
    assert(!cfg.calibrate(64000, 2000, 100));
    assert(!cfg.calibrate(100, 70000, 100));
    assert(!cfg.calibrate(100, 200, 50));
    assert(cfg.calibrate(2300, 61000, 500));
    assert(cfg.lowLimit == 2800 && cfg.highLimit == 60500);
    assert(a.reset(cfg));
    feed(32768, 400);
    assert(a.liveSamples == 143 && a.deadSamples == 257);
    feed(40768, 10);
    feed(32768, 118);
    assert(a.triggers == 1 && a.accepted == 1 && a.hist[1000] == 1);
    assert(a.liveSamples == 144 && a.deadSamples == 384);
    feed(60500, 1);
    assert(a.recovering() && a.clipped == 1);
    a.blank(100);
    assert(a.recovering());
    feed(32768, 255);
    assert(a.recovering());
    feed(34768, 1);
    feed(32768, 256);
    assert(!a.recovering() && a.recoveries == 1 && a.liveSamples == 144);
    assert(a.totalSamples == a.deadSamples + a.liveSamples);

    for (int rail : {1986, 63000}) {
        assert(a.reset({}));
        feed(32857, 600);
        const auto live = a.liveSamples;
        feed(rail, 40000);
        assert(a.recovering() && a.liveSamples == live && !a.accepted);
        feed(30000, 4000); // A stable but displaced baseline is still invalid.
        assert(a.recovering() && a.liveSamples == live);
        feed(32857, 400);
        assert(!a.recovering() && a.liveSamples == live + 144);
    }

    for (double vdd : {3.300, 3.267, 3.234, 3.201}) {
        for (double vref : {3.300, 3.333, 3.366}) {
            const int baseline = std::lround(1.6545 / vref * 65535);
            const int rail = std::lround((vdd - 0.1) / vref * 65535);
            cfg={};
            assert(cfg.calibrate(2000,rail,500));
            assert(a.reset(cfg));
            feed(baseline, 600);
            for (int i = 0; i < 100; ++i) {
                for (int j = 0; j < 60; ++j) {
                    const double z = j / 10.0;
                    const int height = std::lround(60000 * z * z * std::exp(2 * (1 - z)));
                    a.feed(std::min(rail, baseline + height));
                }
                feed(baseline, 400);
            }
            assert(a.clipped == 100 && a.triggers == 100 && !a.accepted);
        }
    }

    cfg = {};
    cfg.average = 40;
    assert(a.reset(cfg));
    feed(32768, 400);
    feed(63000, 1); // The averaging window would hide this excursion.
    assert(a.recovering());
    feed(32768, 300);
    assert(!a.accepted && !a.recovering());

    std::mt19937 rng(2);
    std::normal_distribution<double> noise(0, 12);
    double peak = 0;
    for (int i = 0; i < 2000000; ++i)
        peak = std::max(peak, std::abs(noise(rng)));
    unsigned pilot[]{unsigned(peak),100,1,0};
    assert(mca::chooseGain(pilot,4,12)==1);
    unsigned signal[]{198,200,190};
    assert(mca::chooseGain(signal,3,32)==1);
    assert(mca::chooseGain(signal,3,12)==64);
    assert(cfg.calibrate(2300,61000,500,8));
    assert(cfg.calibratedFor(8));
    assert(!cfg.calibrate(60000,100,10,8) && !cfg.calibratedFor(8));
    cfg={};
    assert(cfg.calibrate(2300,61000,500));
    for(int stage: {0,1,2}){
        assert(a.reset(cfg));
        assert(!a.triggerRateHz(2e6));
        if(stage)feed(33557,1000);
        if(stage==1)a.blank(100);
        if(stage==2)feed(40000,1050);
        feed(33557,50);
        feed(63000,5);
        auto before=a.liveSamples;
        feed(33557,256);
        assert(!a.recovering() && a.liveSamples==before);
        feed(33557,400);
        assert(a.liveSamples==before+400);
        feed(43557,10);feed(33557,200);
        assert(a.accepted==1 && a.hist[1250]==1);
        assert(a.triggerRateHz(2e6).value()==a.triggers*2e6/a.liveSamples);
    }
    for(auto mode : {mca::Mode::Precision,mca::Mode::Balanced,mca::Mode::Fast}){
        cfg={};
        cfg.select(mode);
        assert(a.reset(cfg));
        feed(32768,400);
        feed(42768,6);
        feed(37768,4); // still well above threshold
        feed(40768,6);
        feed(32768,140);
        assert(a.pileup==1 && a.accepted==0 && a.triggers==1);
    }
}
