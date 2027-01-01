#pragma once
#include <algorithm>
#include <array>
#include <optional>
#include <cmath>
#include <cstdlib>
#include <cstdint>

namespace mca {
// Each callback must frame both bytes in one active-low CS transaction (SPI mode 0).
template<class Write> bool program(unsigned gain, Write write) {
    constexpr uint8_t first[]{0,1,2,4,6,7,6,7};
    unsigned k=0;
    while(k<8 && (1u<<k)!=gain) ++k;
    if(k==8) return false;
    // Acquisition must remain inhibited until the board has settled and re-zeroed.
    write(2,0x40,0);
    write(1,0x40,first[k]);
    if(k>=6) write(2,0x40,2);
    return true;
}

enum class Mode { Precision, Balanced, Fast };

struct Config {
    unsigned bins=4096, average=1, threshold=500, fullScale=32768;
    int polarity=1;
    unsigned gate=100, holdoff=128, timeout=1024; // Samples at 2 MS/s
    bool interpolate=true;
    void select(Mode mode) {
        // Minimum dead interval. A pulse tail can extend it.
        holdoff = mode==Mode::Precision ? 128 : mode==Mode::Balanced ? 64 : 32;
    }
    // Maximum peak-to-peak noise in a quiet 256-sample raw ADC window.
    unsigned quietSpan=256;
    // Conservative simulation limits. Calibrate at each gain using measured
    // onset of clipping, in ADC codes, including rail mismatch and drift.
    unsigned lowLimit=5000, highLimit=60000;
    // Independent of the trigger. Set to at least eight times quiet RMS.
    unsigned pileupThreshold=256;
private:
    unsigned calibrationGain=0, savedLow=0, savedHigh=0;
public:
    bool calibratedFor(unsigned gain) const {
        return gain && calibrationGain==gain && savedLow==lowLimit && savedHigh==highLimit;
    }
    bool calibrate(unsigned low, unsigned high, unsigned guard, unsigned gain=1) {
        calibrationGain=0;
        if(!gain || gain>128 || (gain & (gain-1)) || !guard) return false;
        if(high>65535 || low>=high || guard>=(high-low)/2) return false;
        lowLimit=low+guard;
        highLimit=high-guard;
        savedHigh=highLimit;
        savedLow=lowLimit;
        calibrationGain=gain;
        return true;
    }
};
struct Analyzer {
    Config cfg;
    std::array<uint32_t,16384> hist{};
    uint64_t accepted=0, clipped=0, pileup=0, deadSamples=0, recoveries=0;
    uint64_t totalSamples=0,liveSamples=0,late=0,invalid=0;
    uint64_t triggers=0, overloads=0;
    // Estimate trigger arrivals per live second. Pileup can bias this estimate.
    std::optional<double> triggerRateHz(double sampleRate) const {
        if(!liveSamples || !(sampleRate>0) || !std::isfinite(sampleRate)) return {};
        return double(triggers)*sampleRate/double(liveSamples);
    }
    bool recovering() const { return inRecovery; }
    // Keep previously accumulated bins through explicitly inhibited intervals.
    void blank(uint64_t samples){
        totalSamples+=samples;
        deadSamples+=samples;
        if(age) ++invalid;
        relearn();
    }
    bool reset(Config c) {
        if(!c.pileupThreshold || c.pileupThreshold>=c.fullScale || !c.quietSpan || c.quietSpan>=65536 || c.lowLimit>=c.highLimit || c.highLimit>65535 ||
           c.highLimit-c.lowLimit<=2*c.threshold ||
           c.bins<256 || c.bins>hist.size() || (c.bins&(c.bins-1)) ||
           (c.polarity!=1 && c.polarity!=-1) || c.threshold<2 || c.threshold>=c.fullScale ||
           c.fullScale>65535 || c.average<1 || c.average>40 ||
           c.fullScale%c.bins || c.gate<2 || c.holdoff<3 || c.timeout<=std::max(c.gate,c.holdoff)) return false;
        totalSamples=liveSamples=late=invalid=triggers=overloads=0;
        inRecovery=false;
        quiet=0;
        hist.fill(0);
        accepted=clipped=pileup=deadSamples=recoveries=0;
        relearn();
        cfg=c;
        return true;
    }
    // Returns a zero-based bin on acceptance, -1 otherwise.
    int feed(uint16_t code) {
        ++totalSamples;
        ++deadSamples;
        // Check the raw sample before averaging, including startup and idle.
        // Never learn a saturated rail as a new baseline.
        if(code<=cfg.lowLimit || code>=cfg.highLimit) {
            if(!inRecovery) {
                if(!age && nbase==256 && !opposite &&
                   cfg.polarity*(int(code)-int((base+128)/256))>=int(cfg.threshold))
                    ++triggers;
                ++overloads;
                ++clipped;
                hadBaseline=nbase==256;
                if(hadBaseline) recoveryCenter=int((base+128)/256);
                inRecovery=true;
                relearn();
            }
            quiet=0;
            return -1;
        }
        if(inRecovery) {
            // Require a continuous return to the pre-overload operating point.
            // Any intervening pulse restarts qualification. This time is dead.
            if((hadBaseline && std::abs(int(code)-recoveryCenter)>int(cfg.threshold)) ||
               !quietSample(code,quiet)) quiet=0;
            else {
                if(!quiet) base=0;
                base+=code;
                if(++quiet<256) return -1;
                // Reuse the qualified samples. A second unguarded learning
                // window could absorb the next pulse into the baseline.
                nbase=256;
                int mean=int((base+128)/256);
                ring.fill(uint16_t(mean));
                sum=mean*int(cfg.average);
                warm=cfg.average;
                inRecovery=false;
                ++recoveries;
                quiet=0;
            }
            return -1;
        }
        sum+=int(code)-ring[index];
        ring[index]=code;
        index=(index+1)%cfg.average;
        if(warm<cfg.average) {++warm;return -1;}
        int sample=sum/int(cfg.average);
        if(nbase<256) {
            if(!quietSample(sample,nbase)){
                base=0;
                nbase=0;
                return -1;
            }
            base+=sample;
            ++nbase;
            return -1;
        }
        int height=cfg.polarity*(sample-int((base+128)/256));
        if(!age && height<int(cfg.threshold)){
            if(height<=-int(cfg.threshold)){
                // Count out-of-band samples even when triggers interrupt the plateau.
                if(!stable || std::abs(sample-anchor)>int(cfg.threshold/4)){
                    stable=0; candidate=0; anchor=sample;
                }
                candidate+=sample;
                ++stable;
                ++opposite;
                if(stable>=256 || opposite>=cfg.timeout){
                    ++recoveries;
                    if(stable>=256){
                        base=candidate;
                        prev=0;
                        opposite=stable=0;
                    } else relearn();
                }
                return -1;
            }
            opposite=stable=0;
            ++liveSamples; --deadSamples;
            prev=height;
            base+=sample-int((base+128)/256);
            return -1;
        }
        if(!age){
            uncertain=opposite!=0;
            stable=0;
            if(!uncertain) { ++triggers; ++liveSamples; --deadSamples; }
        }
        ++age;
        if(age>=cfg.timeout) { ++invalid; ++recoveries; relearn(); return -1; }
        // A second pulse may arrive before the first returns to baseline.
        // Look for both a significant drop and a renewed rise from the valley.
        const int separation=int(std::max(cfg.threshold,cfg.pileupThreshold));
        if(age==1) valley=height;
        if(!falling && peak-height>=separation) { falling=true; valley=height; }
        if(falling) {
            valley=std::min(valley,height);
            if(height-valley>=separation) multiple=true;
        } else valley=height;
        if(age<=cfg.gate && height>peak) {
            left=prev;
            peak=height;
            right=height;
            peakAge=age;
        } else if(age==peakAge+1) right=height;
        if(age>cfg.gate && height>peak) overrun=true;
        prev=height;
        if(height<int(cfg.threshold/2)) {
            below=true;
            ++tailQuiet;
        } else tailQuiet=0;
        if(below && height>=separation) multiple=true;
        // Hold the baseline through the tail. Reject a second resolved crossing.
        if(age<cfg.holdoff || tailQuiet<6) return -1;
        // Fit a parabola only to a strict local maximum. Round once per event.
        if(cfg.interpolate && peak>left && peak>right) {
            int64_t delta=right-left;
            int den=8*(2*peak-left-right);
            peak+=int((delta*delta+den/2)/den);
        }
        int result=-1;
        if(uncertain) ++invalid;
        else if(peak>=int(cfg.fullScale)) ++clipped;
        else if(multiple) ++pileup;
        else if(overrun) ++late;
        else {
            result=uint32_t(peak)*cfg.bins/cfg.fullScale;
            ++hist[result]; ++accepted;
        }
        age=peakAge=tailQuiet=0;peak=0;falling=uncertain=overrun=below=multiple=false;
        return result;
    }
private:
    bool inRecovery=false,hadBaseline=false;
    unsigned quiet=0;
    int recoveryCenter=0,minBase=0,maxBase=0;
    bool quietSample(int value,unsigned count){
        if(!count) minBase=maxBase=value;
        minBase=std::min(minBase,value);
        maxBase=std::max(maxBase,value);
        return maxBase-minBase<=int(cfg.quietSpan);
    }
    void relearn(){
        quiet=0;
        ring.fill(0);
        index=warm=nbase=age=opposite=stable=peakAge=tailQuiet=0;
        sum=peak=prev=left=right=0;
        base=0;
        falling=uncertain=overrun=below=multiple=false;
    }
    int valley=0,anchor=0,candidate=0;
    bool falling=false;
    unsigned stable=0,opposite=0,peakAge=0,tailQuiet=0;
    int prev=0,left=0,right=0;
    std::array<uint16_t,40> ring{};
    unsigned index=0,warm=0,nbase=0,age=0;
    int sum=0,peak=0;
    int64_t base=0;
    bool uncertain=false,overrun=false,below=false,multiple=false;
};
}
