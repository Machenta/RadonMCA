#pragma once

#include <QtWidgets/QMainWindow>
#include <QtWidgets/qmessagebox.h>
#include <QTimer> 
#include <QThread>
#include <QPointer>
#include <QMutex>
#include <QRegularExpression>
#include <QByteArray>
#include "ui_MainWindow.h"
#include "devicesettings.h"
#include "Metrics.h"
#include "PausableTimer.h"
#include "acquisitionsettingswindow.h"
#include <vector>
#include <map>
#include "Spectrum.h"
class SpectrumPlot;
#include "AnalysisWindow.h"
#include <QFileDialog>


class MainWindow : public QMainWindow
{
    Q_OBJECT

    public:
        MainWindow(QThread* metrics_thread, QMutex* savefile_mutex, QMutex* settings_mutex, QWidget *parent = nullptr);
        ~MainWindow();
    
    private:
        Ui::MainWindowClass *ui;
        AcquisitionSettingsWindow* acquisitionSettingsWindow;
        //AnalysisWindow* analysisWindow;
        QPointer<AnalysisWindow> analysisWindow;
        DeviceSettings* settings;
        Metrics* metrics;
        QMutex* savefile_mutex;
        QMutex* settings_mutex;
        QMutex* data_mutex;
        PausableTimer data_timer;
        QElapsedTimer data_timer_elapsed;
        QVector<int> ADC_Reading_vec; //values from ADC which are to be used for the plot
        QByteArray data; //data received from the Arduino
        QByteArray sourceData;
        std::map <int, int> ADC_Reading_map; //values from ADC which are to be used for the plot
        QVector<int> plot_vals; //values from ADC which are to be used for the plot
        QElapsedTimer timer;
        Spectrum display;
        SpectrumPlot *plot;
        QThread* metrics_thread;
        int refresh_ms;


        bool acquisitionPaused;
        QString serialPortStatus;
        QString acquisitionStatus;
        bool deviceSetup;

    private slots:
    
        //button presses and other user actions
        void launch_DeviceSetup();
        void launchAcquisitionSetup();
        void toggleLinLog();

        //other functions
        void refreshPlot();
        void updateMetricsTable();
        void updatePlotMetrics();
        void getCopySettings();
        void getDefaultAcquisitionSettings();
        void getRegionBounds();
        void launchAnalysisWindow();

        

        
        
    public slots:
        //button presses and other user actions
        void startButtonPressed();
        void pauseButtonPressed();
        void resumeButtonPressed();
        void stopButtonPressed();
        void saveFileUserRequest();

        void updateSerialConnectionStatus(QString status);
        void DataTimerTimeout();
        void onAcquisitionTimeEnd();
        void handleNewDataRefreshLoop(QVector<int> data_vec, Metrics metrics);
        void requestSaveFile();
        void clearPlot();
        void updatePlotBounds();
        void updateCursorPosition();
        void stopThread();

    signals:
        void settingsChanged(DeviceSettings::Settings settings);
        void startButtonPressedSignal();
        void stopButtonPressedSignal();
        void dataTimerTimeoutSignal(qint64 time_elapsed_ms);
        void saveFileRequested();
        void clearMetricsObj();
        void acquisitionSettingsAccepted(qint64 tAcq, qint64 nAcq, QString default_filename, QString save_directory);
        void saveFileSettingsChanged(QString filename, QString save_dir);
        void resumeAcquisitionSignal();
        void stopAcquisitionSignal();
        void clearSignal();
};
