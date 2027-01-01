#pragma once
#include "Device.h"
#include "Spectrum.h"
#include "Metrics.h"
#include <QElapsedTimer>
#include <QMainWindow>
#include <QTimer>
#include <optional>

class SpectrumPlot;
class QLabel;
class QComboBox;
class QPushButton;
class Dashboard : public QMainWindow {
public:
    explicit Dashboard(bool mock);
private:
    void advance();
    void refresh();
    void changeSource(int index);
    void reset();
    void toggle();
    void save();

    Device device;
    Metrics metrics;
    Spectrum spectrum;
    std::optional<MockDetector> detector;
    QTimer timer;
    QElapsedTimer clock;
    QString started;
    int speed = 10;
    bool running = false;
    SpectrumPlot *plot;
    QComboBox *source;
    QPushButton *play, *configure;
    QWidget *speeds;
    QLabel *status, *note;
    QLabel *values[4];
    QLabel *counts[2][3];
    QLabel *names[2];
};
