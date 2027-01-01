#pragma once
#include "mca.hpp"
#include <cmath>

namespace mca {
// Pilot window captured at unity, relative to the measured quiet baseline.
// Use the absolute maximum to protect both polarities. No signal means unity.
inline unsigned chooseGain(unsigned peakCodes, double noiseRms=12.0) {
    // A noise-only pilot can reach 5–6 sigma in a long acquisition.
    if(!std::isfinite(noiseRms) || noiseRms<=0 ||
       peakCodes<=std::max(64.0,8*noiseRms)) return 1;
    unsigned gain=1;
    while(gain<128 && peakCodes<=22000/(gain*2)) gain*=2;
    return gain;
}
// Hardware adapter supplies blocking SPI and inhibit/settling. No writes in a run.
class Run {
    Analyzer analyzer;
    unsigned gain=1;
    double fine=1;
    bool running=false;
public:
    template<class Write> bool start(unsigned g,double scale,Config cfg,Write write){
        if(running || !std::isfinite(scale) || scale<0.5 || scale>2 ||
           !g || g>128 || (g&(g-1))) return false;
        if(!analyzer.reset(cfg)) return false;
        program(g,write);
        gain=g; fine=scale; running=true;
        return true;
    }
    void stop(){ running=false; }
    int feed(uint16_t code){return running ? analyzer.feed(code) : -1;}
    void blank(uint64_t n){if(running) analyzer.blank(n);}
    const Analyzer& spectrum() const {return analyzer;}
    unsigned analogGain() const {return gain;}
    // Scale the axis, preserving integer bin populations.
    double inputVolts(unsigned bin,double adcRef=3.3) const {
        return (bin+0.5)*analyzer.cfg.fullScale/analyzer.cfg.bins*adcRef/65535* fine/gain;
    }
};
}
