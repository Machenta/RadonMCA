#include "MainWindow.h"
#include "SpectrumPlot.h"
#include <QIntValidator>



#ifndef NDEBUG // If in debug mode
#define DEBUG_PRINT(x) qDebug() << x
#else // If in release mode
#define DEBUG_PRINT(x) ((void)0) // No debug output
#endif

MainWindow::MainWindow(QThread* metrics_thread, QMutex* savefile_mutex, QMutex* settings_mutex, QWidget *parent)
    : QMainWindow(parent), metrics_thread(metrics_thread), savefile_mutex(savefile_mutex), settings_mutex(settings_mutex),
    ui (new Ui::MainWindowClass),
    settings (new DeviceSettings(this))
	,metrics (new Metrics())
	,data_timer(this)
	,acquisitionSettingsWindow(new AcquisitionSettingsWindow(this))
	//,analysisWindow(new AnalysisWindow(this))
	,data_mutex(new QMutex())
	


{
	acquisitionPaused = false;
    ui->setupUi(this);
    resize(980,710);
    ui->mainToolBar->hide();
    ui->ToolbarWidget->setFixedHeight(42);
    ui->horizontalLayout_2->setContentsMargins(0,0,0,0);
    ui->gridLayout->setSizeConstraint(QLayout::SetDefaultConstraint);
    auto closeButton = new QPushButton("Close");
    ui->horizontalLayout->addWidget(closeButton);
    connect(closeButton,&QPushButton::clicked,this,&QWidget::close);
    ui->statusBar->hide();
    ui->gridLayout->setContentsMargins(15,8,15,15);
    ui->gridLayout->setSpacing(10);
    ui->gridLayout->setRowStretch(1,1);
    ui->acquisitionMetrics->setVerticalSpacing(6);
    ui->peak1_label->setStyleSheet("color:#ffc06a;font-weight:bold");
    ui->peak2_label->setStyleSheet("color:#bc9cff;font-weight:bold");
    ui->acquisition_status->setStyleSheet("color:#5ce6b8;font-weight:bold");
    ui->acquisition_status_label->setText("Status");
    ui->n_acquisitions_label->setText("Runs");
    ui->current_acquisition_label->setText("Current run");
    ui->n_channel_label->setText("Channels");
    ui->lin_log_button->setText("Log scale");
    ui->lin_log_button->setCheckable(true);
    for (auto edit : ui->centralWidget->findChildren<QLineEdit*>()) {
        edit->setMaximumWidth(92);
        edit->setValidator(new QIntValidator(0,edit==ui->plot_max_entry?1024:1023,edit));
    }
    plot_vals.fill(0,1024);
    plot = new SpectrumPlot(display);
    auto layout = new QVBoxLayout(ui->PlotdrawWidget);
    layout->setContentsMargins(0,0,0,0);
    layout->addWidget(plot);
    getRegionBounds();

	refresh_ms = 100;
	//"Not Started", "Running", "Paused", "Stopped"
	acquisitionStatus = "Not Started";
	data_timer.setInterval(refresh_ms);

    connect(ui->actionDevice_Setup, &QAction::triggered, this, &MainWindow::launch_DeviceSetup);
	connect(ui->actionAcquisition_Setup, &QAction::triggered, this, &MainWindow::launchAcquisitionSetup);
	connect(ui->actionRadon_Analysis, &QAction::triggered, this, &MainWindow::launchAnalysisWindow);
	connect(ui->start_button, &QPushButton::clicked, this, &MainWindow::startButtonPressed);
	connect(ui->stop_button, &QPushButton::clicked, this, &MainWindow::stopButtonPressed);
	connect(ui->plot_min_entry, &QLineEdit::textChanged, this, &MainWindow::updatePlotBounds);
	connect(ui->plot_max_entry, &QLineEdit::textChanged, this, &MainWindow::updatePlotBounds);
	connect(ui->channel_select_entry, &QLineEdit::textChanged, this, &MainWindow::updateCursorPosition);
	connect(&data_timer, &QTimer::timeout, this, &MainWindow::DataTimerTimeout);

	//connecting the user inputs 
	connect(ui->plot_min_entry, &QLineEdit::textChanged, this, &MainWindow::updatePlotMetrics);
	connect(ui->plot_max_entry, &QLineEdit::textChanged, this, &MainWindow::updatePlotMetrics);
	connect(ui->threshold_entry, &QLineEdit::textChanged, this, &MainWindow::refreshPlot);
	connect(ui->saveFileAction, &QAction::triggered, this, &MainWindow::saveFileUserRequest);
	connect(ui->clear_button, &QPushButton::clicked, this, &MainWindow::clearPlot);
	connect(ui->lin_log_button, &QPushButton::clicked, this, &MainWindow::toggleLinLog);

	connect(ui->lower_peak1, &QLineEdit::textChanged, this, &MainWindow::getRegionBounds);
	connect(ui->upper_peak1, &QLineEdit::textChanged, this, &MainWindow::getRegionBounds);
	connect(ui->lower_peak2, &QLineEdit::textChanged, this, &MainWindow::getRegionBounds);
	connect(ui->upper_peak2, &QLineEdit::textChanged, this, &MainWindow::getRegionBounds);


	//connect the settings dialog button "Apply" button to propagate the changes to the model class
	connect(settings->getApplyButton(), &QPushButton::clicked, this, &MainWindow::getCopySettings);

    getDefaultAcquisitionSettings();
    deviceSetup = false;
    updateMetricsTable();
}

MainWindow::~MainWindow()
{
    delete ui;
    delete metrics;
    delete data_mutex;
}

/*
@brief: Launches the acquisition device setup dialog 

The device must be configured before acquisition can begin. 
*/
void MainWindow::launch_DeviceSetup()
{

    //launch the settings dialog 
    int ret = settings->exec();
	DEBUG_PRINT("Device Setup Dialog Launched");
    if (ret==QDialog::Accepted) {
        // the user clicked the OK button in the dialog
        const DeviceSettings::Settings p = settings->settings();
        // do something with the settings, e.g. update the serial port configuration
		deviceSetup = true;
		DEBUG_PRINT("Device Setup Dialog Accepted");
    }
	return;
}

/* 
* @brief: Launches the acquisition settings dialog to setup basic acquisition parameters
* 
* The acquisition parameters are used to setup the necessary timers and conditions to run the 
* acquisition for the appropriate amount of time and number of times.
* 
* It retrieves: 
* -Acquisition Time - in seconds
* -Number of acquisitions 
* -Default file name
* -Save directory
* 
* @emits: acquisitionSettingsAccepted(qint64, qint64, QString, QString) - signal to the model class to setup the acquisition
*/
void MainWindow::launchAcquisitionSetup()
{
	int result = acquisitionSettingsWindow->exec();
	if (result == QDialog::Accepted)
	{
		qint64 acquisitionTime = acquisitionSettingsWindow->getAcq_t();
		qint64 numAcquisitions = acquisitionSettingsWindow->getAcq_n();
		QString default_filename = acquisitionSettingsWindow->getDefault_filename();
		refresh_ms = acquisitionSettingsWindow->getRefresh_ms();
		//QString save_directory = acquisitionSettingsWindow->onSelectDirectoryButtonClicked();
		QString save_directory = acquisitionSettingsWindow->save_dir;
		emit acquisitionSettingsAccepted(acquisitionTime, numAcquisitions, default_filename, save_directory);
		this->metrics->n_acq = numAcquisitions;
		this->metrics->preset_time_ms = acquisitionTime*1000;
		this->metrics->preset_time = acquisitionTime;
		this->metrics->save_file_name = default_filename;
		this->metrics->save_folder_name = save_directory;
		getDefaultAcquisitionSettings();
		updateMetricsTable();
		
	}
	else
	{
		DEBUG_PRINT("Acquisition Settings Rejected");
	}
	return;
}

/*
* @brief: Starts all necessary timers to begin the acquisition process
* 
* 
*/
void MainWindow::startButtonPressed()
{
	if (acquisitionStatus == "Paused" || acquisitionStatus == "Not Started") {

		if (!deviceSetup)
		{
			QMessageBox::warning(this, "Device not setup", "Please setup the device before starting the acquisition");
			return;
		}
		else
		{
			data_timer.start(refresh_ms);
			data_timer_elapsed.start();
			emit startButtonPressedSignal();
			DEBUG_PRINT("Timer Started");
			acquisitionPaused = true;
			ui->acquisition_status->setText("Running");
			acquisitionStatus = "Running";
			
		}
	}
	else
	{
		resumeButtonPressed();
	}
}

/*
* @brief: pauses the acquisition process, but does not terminate it 
*/
void MainWindow::pauseButtonPressed()
{
	if (deviceSetup)
	{
		DEBUG_PRINT("Pause Button Pressed");
		acquisitionPaused = true;
		//DEBUG_PRINT("Timer Paused");
		//DEBUG_PRINT("Current elapsed time:"  +  QString::number(data_timer_elapsed.elapsed()) + " ms");
		//m_timer.resume();
		data_timer.pause();
		//data_timer.start(1000);
		//emit startButtonPressedSignal();
		//DEBUG_PRINT("Timer Started");
		ui->acquisition_status->setText("Paused");
		acquisitionStatus = "Paused";
	}
	return;
}

/*
* @brief: resumes the acquisition process after it has been paused
*/
void MainWindow::resumeButtonPressed()
{
	if(deviceSetup)
	{
		DEBUG_PRINT("Resume Button Pressed");
		DEBUG_PRINT("Timer Resumed");
		DEBUG_PRINT("Current elapsed time:" + QString::number(data_timer.elapsedTime()) + " ms");
		//m_timer.resume();
		data_timer.resume();
		ui->acquisition_status->setText("Running");
		//data_timer.start(1000);
		//emit startButtonPressedSignal();
		//DEBUG_PRINT("Timer Started");
		emit resumeAcquisitionSignal();
		acquisitionStatus = "Running";
	}
	return;
}

/*
* @brief: stops the acquisition process and terminates the acquisition
* 
* @emits: stopButtonPressedSignal() - signal to the model class to stop the acquisition
*/
void MainWindow::stopButtonPressed()
{
		if (deviceSetup)
		{
			if (acquisitionPaused)
			{
				//print to the console "Stop Button Pressed"
				DEBUG_PRINT("Stop Button Pressed");
				//data_timer.pause();
				data_timer.pause();
				ui->acquisition_status->setText("Stopped");
				ui->start_button->setText("Resume");
				emit stopAcquisitionSignal();
				acquisitionStatus = "Stopped";
			}
			else
			{
				//this->closeSerialPort();
				emit stopButtonPressedSignal();
				DEBUG_PRINT("Timer Stopped");
				acquisitionPaused = true;
				ui->acquisition_status->setText("Acquisition Ended");
				acquisitionStatus = "Stopped";
			}
		}
}

/*
* @brief:  refreshes the plot with the new data
* 
* This is run whenever the data timer times out. It updates the plot with the new data
* Replaces the current data with the new data. 
* Auto scales the y-axis to the max value of the data. 
*/
void MainWindow::refreshPlot()
{
    const int threshold = ui->threshold_entry->text().toInt();
    for (int i=0;i<1024;++i)
        display.bins[i] = i<threshold ? 0 : plot_vals[i];
    updateCursorPosition();
    getRegionBounds();
}

void MainWindow::updateMetricsTable() 
{

	ui->acquisition_status ->setText(metrics->acq_status);
	ui->start_time ->setText(metrics->start_time);

	if (metrics->preset_time == 2147483647) {
		ui->preset_time->setText("Infinite");
	}
	else {
		ui->preset_time ->setText(QString::number(metrics->preset_time));
	}
	ui->n_channels ->setText(QString::number(metrics->n_channels));
	ui->n_acquisitions->setText(QString::number(metrics->n_acq));
	ui->current_acquisition->setText(QString::number(metrics->current_acq));
	ui->time_elapsed->setText(QString::number(static_cast<float>(metrics->time_elapsed_ms)/1000));
	ui->live_time ->setText(QString::number(static_cast<float>(metrics->time_elapsed_ms) / 1000));
	//ui->live_time ->setText(QString::number(metrics->live_time));
	ui->total_counts ->setText(QString::number(metrics->total_counts));
	ui->count_rate->setText(QString::number(metrics->acq_rate));
	return;
}

/*
* @brief: Update the plot with the user inputs for plot manipulation
* 
* This function is executed everytime the user alters any of the plot manipulation inputs,
* which are the plot min, plot max, cursor position, and threshold, as well as the peak select inputs.
* 
*/
void MainWindow::updatePlotMetrics()
{
	//metrics->plotMin = ui->plot_min_entry->text().toInt();
	try {
		//plot manipulation inputs
		metrics -> plotMin = ui -> plot_min_entry -> text().toInt();
		metrics -> plotMax = ui -> plot_max_entry -> text().toInt();
		metrics -> cursor_xpos = ui -> channel_select_entry -> text().toInt();
		metrics -> threshold = ui -> threshold_entry -> text().toInt();

		//peak select inputs
		metrics ->peak1_xmin = ui -> lower_peak1 -> text().toInt();
		metrics ->peak1_xmax = ui -> upper_peak1 -> text().toInt();
		metrics ->peak2_xmin = ui -> lower_peak2 -> text().toInt();
		metrics ->peak2_xmax = ui -> upper_peak2 -> text().toInt();

		// Do something with the input value
		DEBUG_PRINT("plotMin = " << metrics->plotMin);
		DEBUG_PRINT("plotMax = " << metrics->plotMax);
	}
	catch (const std::invalid_argument& e) {
		// Handle the invalid input (e.g. show an error message)
		DEBUG_PRINT("Invalid input: " << e.what());
	}
	catch (const std::out_of_range& e) {
		// Handle the out-of-range input (e.g. show an error message)
		DEBUG_PRINT("Input out of range: " << e.what());
	}
}


/*
* @brief: Retrieves a copy of the settings of the acquisition device
* 
* This is the function that is called when the user clicks the "Apply" button on the device settings window.
* It is used to get the settings and pass them to the acquisition device, through the signal/slot mechanism, 
* which passes through the Model class.
* 
* @emits: settingsChanged signal with the new settings to the handler in the Model class
*/
void MainWindow::getCopySettings()
{
	settings->apply();
	//settings->printSettings();
	const DeviceSettings::Settings p = settings->m_currentSettings;
	emit settingsChanged(p);
}

void MainWindow::stopThread()
{
	metrics_thread->quit();
	metrics_thread->wait();
}

/*
* @brief: Block that is run when the data timer times out for every refresh cycle
* 
* It updates the metrics table with the new metrics, and emits a signal to the Model class 
* to handle the timeout
*/
void MainWindow::DataTimerTimeout()
{
	qint64 elapsed_time = data_timer.elapsedTime();
	DEBUG_PRINT("Elapsed time (ms) is: " << elapsed_time);
	this->metrics ->time_elapsed_ms = elapsed_time;
	this->metrics->elapsed_seconds = elapsed_time / 1000;
	this->metrics->live_time = elapsed_time / 1000;
	updateMetricsTable();
	//qint64 elapsed_time1 = data_timer.totalElapsedTime;
	emit dataTimerTimeoutSignal(elapsed_time);
	
}

/*
* @brief: Runs when data is received from the acquisition device through the Model class
* 
* It replaces the current metrics with the new updated metrics.
* Refreshed the plot and updates the metrics table. 
* It is triggered by the data timer time out, as the handler for the data timer timeout emits this signal.
*/
void MainWindow::handleNewDataRefreshLoop(const QVector<int> data_vec, const Metrics metrics)
{
	//settings_mutex->lock();
	plot_vals = data_vec;
	this->metrics->replace(metrics);
	DEBUG_PRINT("New data received");
	refreshPlot();
	updateMetricsTable();
	//settings_mutex->unlock();
}

/*
* @brief: Requests a save file to the Model class
* 
* The Model class is responsible for handling the save file request, because it has
* all the relevant information such as metrics and acquisition data.
*/
void MainWindow::requestSaveFile()
{
	emit saveFileRequested();

}

/*
* @brief : Handles the acquisition time end event
* 
* Resets the timers and clears the plot and the metrics table for the next acquisition
* It also sends the signal to the Model class to clear the metrics object for the next acquisition
* and starts the next acquisition if there are more acquisitions to be done.
*/
void MainWindow::onAcquisitionTimeEnd()
{
	if (this->metrics->current_acq < this->metrics->n_acq) {
		//this->metrics->print();
		this->clearPlot();
		data_timer.stop();
		data_timer_elapsed.invalidate();
		DEBUG_PRINT("Acquisition time has ended");
		DEBUG_PRINT("Starting next acquisition");
		emit clearMetricsObj();
		emit startButtonPressedSignal();
		data_timer.start(refresh_ms);
		data_timer_elapsed.restart();
		this->metrics->current_acq += 1;
		startButtonPressed();
		updateMetricsTable();
	}
	else
	{
		DEBUG_PRINT("Acquisition time has ended");
		DEBUG_PRINT("All acquisitions have been completed");
		//this->metrics->print();
		data_timer.stop();
		data_timer_elapsed.invalidate();
		updateMetricsTable();
	}
}

void MainWindow::clearPlot()
{
	//reset the series that makes up the plot points

	plot_vals.fill(0);
	refreshPlot();
	this->metrics->time_elapsed_ms = 0;
	this->metrics->elapsed_seconds = 0;
	this->metrics->total_counts = 0;
	this->metrics->acq_rate = 0;
	this->metrics->live_time = 0;
	if (acquisitionStatus == "Stopped")
	{
		//data_timer.start(refresh_ms);
		data_timer.reset();
	}
	else
	{
		data_timer.reset();
		data_timer.start(refresh_ms);
	}
	//data_timer.start(refresh_ms);
	emit clearSignal();
}

/*
* @brief: Handles the acquisition settings window "Apply" button click
* 
* Propagates the accepted settings when configuring the acquisition device to the Model class
*/
void MainWindow::getDefaultAcquisitionSettings()
{
	qint64 acquisitionTime = acquisitionSettingsWindow->getAcq_t();
	qint64 numAcquisitions = acquisitionSettingsWindow->getAcq_n();
	QString default_filename = acquisitionSettingsWindow->getDefault_filename();
	//QString save_directory = acquisitionSettingsWindow->onSelectDirectoryButtonClicked();
	emit acquisitionSettingsAccepted(acquisitionTime,
										numAcquisitions, 
										default_filename, 
										this->acquisitionSettingsWindow->save_dir);
}




void MainWindow::updatePlotBounds()
{
    int first=ui->plot_min_entry->text().toInt();
    int end=ui->plot_max_entry->text().isEmpty()?1024:ui->plot_max_entry->text().toInt();
    if (first>=0 && first<end && end<=1024) {
        plot->first=first;
        plot->end=end;
        plot->update();
    }
}

void MainWindow::updateCursorPosition()
{
    const auto text=ui->channel_select_entry->text();
    plot->cursorChannel=text.isEmpty()?-1:text.toInt();
    ui->channel_select_counts->setText(plot->cursorChannel<0 ? "—" : QString::number(plot_vals.value(plot->cursorChannel)));
    plot->update();
}

void MainWindow::toggleLinLog()
{
    plot->logScale=ui->lin_log_button->isChecked();
    plot->update();
}

void MainWindow::saveFileUserRequest()
{
	QString fileName = QFileDialog::getSaveFileName(
		this,
		tr("Save File"),
		"",
		tr("Text Files (*.csv);;All Files (*)"));

	if (!fileName.isEmpty())
	{
		// Extract the directory
		QFileInfo fileInfo(fileName);
		QString dirPath = fileInfo.absoluteDir().absolutePath();

		// Emit the signal with the directory and the filename
		emit saveFileSettingsChanged(fileName, dirPath);
	}

}


/*
* @brief: Handles the coloring of the peak selection regions in the plot
* 
*/
void MainWindow::getRegionBounds()
{
    auto update = [this](int index, QLineEdit *low, QLineEdit *high, QLabel *result) {
        auto &band=plot->bands[index];
        band.first=low->text().toInt();
        band.last=high->text().toInt();
        if (low->text().isEmpty() || high->text().isEmpty() || band.first>=band.last || band.last>1023) {
            band.last=-1;
            result->setText("—");
            return;
        }
        // Preserve the classic endpoint baseline for existing acquisitions.
        const auto &bins=display.bins;
        double net=-0.5*(bins[band.first]+bins[band.last])*(band.last-band.first);
        for (int i=band.first;i<=band.last;++i) net+=bins[i];
        result->setText(QString::number(net));
    };
    update(0,ui->lower_peak1,ui->upper_peak1,ui->counts1);
    update(1,ui->lower_peak2,ui->upper_peak2,ui->counts2);
    plot->update();
}

void MainWindow::updateSerialConnectionStatus(QString status)
{
	if (status == "Open")
	{
		serialPortStatus = status;
		DEBUG_PRINT("Status Updated on Main Window");
	}
	else if (status == "Closed")
	{
		serialPortStatus = status;
	}
	else if (status == "Error")
	{
		serialPortStatus = status;
	}
	else if (status == "Not Connected")
	{
		serialPortStatus = "Unknown";
	}
}

void MainWindow::launchAnalysisWindow()
{
	analysisWindow = new AnalysisWindow(this->metrics, this);
	if (!analysisWindow.isNull()) {
		analysisWindow->setAttribute(Qt::WA_DeleteOnClose);
        analysisWindow->show();
	}
}



