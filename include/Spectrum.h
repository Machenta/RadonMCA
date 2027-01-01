#pragma once
#include <QString>
#include <array>
#include <random>

struct Region {
    int first, last;
    const char *color;
};
inline constexpr Region regions[] = {{451, 529, "#ffc06a"}, {586, 676, "#bc9cff"}};

struct Peak {
    qint64 gross, background;
    qint64 net() const { return gross - background; }
};

struct Spectrum {
    std::array<qint64, 1024> bins{};
    qint64 total = 0;
    double seconds = 0;

    void record(int channel);
    Peak analyze(Region region) const;
    QString csv(const QString &source, const QString &started) const;
};

class MockDetector {
public:
    explicit MockDetector(bool sample);
    void advance(Spectrum &spectrum, double seconds);
private:
    std::mt19937 engine{std::random_device{}()};
    std::discrete_distribution<int> channels;
    double rate;
};
