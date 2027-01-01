#include "Spectrum.h"
#include <QTextStream>
#include <cmath>
#include <numeric>

void Spectrum::record(int channel)
{
    if (channel > 0 && channel < int(bins.size())) {
        ++bins[channel];
        ++total;
    }
}

Peak Spectrum::analyze(Region region) const
{
    const auto [low, high, color] = region;
    constexpr int width = 16;
    if (low<width || high>=int(bins.size())-width || low>high) return {};
    const auto sum = [this](int a, int b) {
        return std::accumulate(bins.begin()+a, bins.begin()+b+1, qint64{0});
    };
    // Symmetric sidebands integrate a linear baseline over the inclusive ROI.
    const auto sides = sum(low-width, low-1) + sum(high+1, high+width);
    return {sum(low, high), std::llround(double(sides)*(high-low+1)/(2*width))};
}

QString Spectrum::csv(const QString &source, const QString &started) const
{
    QString data;
    QTextStream out(&data);
    out << "Preset time (s): 0\nNumber of channels: 1024\nTotal counts of samples: "
        << total << "\nStart time: " << started << "\nSource: " << source
        << "\nElapsed time: " << QString::number(seconds, 'f', 3) << "\n\n";
    for (auto count : bins)
        out << count << '\n';
    return data;
}

MockDetector::MockDetector(bool sample) : rate(sample ? 82 : 9)
{
    std::array<double, 1024> weights{};
    for (int i = 1; i < int(weights.size()); ++i) {
        auto bell = [i](double center, double sigma) {
            const double z = (i-center)/sigma;
            return std::exp(-0.5*z*z);
        };
        weights[i] = 0.11 + 5*std::exp(-i/56.) + 3*bell(375,19);
        if (sample)
            weights[i] += 18*bell(490,13) + 21*bell(631,15) + 0.6*bell(435,130);
    }
    channels = std::discrete_distribution<int>(weights.begin(), weights.end());
}

void MockDetector::advance(Spectrum &spectrum, double seconds)
{
    if (seconds <= 0) return;
    spectrum.seconds += seconds;
    const auto events = std::poisson_distribution<qint64>(rate*seconds)(engine);
    for (qint64 i = 0; i < events; ++i)
        spectrum.record(channels(engine));
}
