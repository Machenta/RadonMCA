#pragma once
#include "Spectrum.h"
#include <QMainWindow>
#include <QVector>

class Metrics;
class SpectrumPlot;
class QComboBox;
class QLabel;
class QSpinBox;
class QLineEdit;
class QTabBar;
class QSlider;

class AnalysisWindow : public QMainWindow {
    Q_OBJECT
public:
    explicit AnalysisWindow(Metrics *metrics, QWidget *parent = nullptr,
                            const Spectrum *snapshot = nullptr, QString source = {});
    void loadDirectory(const QString &path);
private:
    struct Record {
        Spectrum data;
        QString name, source, started, preset;
    };
    void refresh();
    void populate();
    Metrics *metrics;
    QVector<Record> records;
    Spectrum displayed, sum;
    SpectrumPlot *plot;
    QComboBox *files;
    QTabBar *tabs;
    QSlider *slider;
    QLabel *summary, *notice, *results[2], *activity[2];
    QSpinBox *lower[2], *upper[2], *first, *last;
    QLineEdit *halfLife, *volume, *background;
    QWidget *calculator;
};
