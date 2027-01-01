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

    for (double vdd : {3.300, 3.267, 3.234}) {
        for (double vref : {3.300, 3.333, 3.366}) {
            const int baseline = std::lround(1.6545 / vref * 65535);
            const int rail = std::lround((vdd - 0.1) / vref * 65535);
            assert(a.reset({}));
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
    assert(mca::chooseGain(unsigned(peak)) == 1);
    assert(mca::chooseGain(200, 32) == 1);
    assert(mca::chooseGain(200, 12) == 64);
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
