#include "acquisitionsettingswindow.h"
#include <QIntValidator>
#include <QMessageBox>


AcquisitionSettingsWindow::AcquisitionSettingsWindow(QWidget* parent) :
    QDialog(parent),
    ui(new Ui::AcquisitionSettings)
{
    ui->setupUi(this);
    setWindowTitle("RadonMCA · Acquisition setup");
    auto layout=new QVBoxLayout(this);
    layout->setContentsMargins(20,18,20,18);
    layout->setSpacing(16);
    auto heading = new QLabel("Acquisition setup");
    heading->setProperty("role","heading");
    layout->addWidget(heading);
    layout->addWidget(ui->gridLayoutWidget);
    ui->gridLayout->setSpacing(10);
    layout->addWidget(ui->buttonBox);
    ui->t_acquisitions_label->setText("Run duration (s)");
    ui->n_acquisitions_label->setText("Number of runs");
    ui->savefile_directory_label->setText("Output folder");
    ui->default_filename_label->setText("File prefix");
    ui->select_directory_button->setText("Choose folder…");
    ui->single_run_button->setCheckable(true);
    ui->single_run_button->setText("Continuous");
    for (auto field : {ui->n_acquisitions_entry,ui->t_acquisition_entry,ui->refresh_interval_entry})
        field->setValidator(new QIntValidator(1,INT_MAX,field));
    resize(510,370);
	connect(ui->select_directory_button, &QPushButton::clicked, this, &AcquisitionSettingsWindow::onSelectDirectoryButtonClicked);


	//default acquisition settings
	ui->t_acquisition_entry->setText("3600");
	ui->n_acquisitions_entry->setText("10");
	ui->default_filename_entry->setText("Data");
	ui->directory_entry->setText(QDir::currentPath());
	ui->refresh_interval_entry->setText("50");
	save_dir = QDir::currentPath();

	acq_t = 3600;
	acq_n = 10;
	refresh_ms = 50;
	default_filename = "Data";
	directory = QDir::currentPath();
	infiniteAcquisition = false;

}

AcquisitionSettingsWindow::~AcquisitionSettingsWindow()
{
	delete ui;
}

qint64 AcquisitionSettingsWindow::getAcq_t()
{
	if (infiniteAcquisition) {
		acq_t = INT_MAX;
	}
	else{
		acq_t = ui->t_acquisition_entry->text().toInt();
	}
    return acq_t;
}

qint64 AcquisitionSettingsWindow::getAcq_n()
{
	if (infiniteAcquisition) {
		acq_n = 1;
	}
	else {
		acq_n = ui->n_acquisitions_entry->text().toInt();
	}
	return acq_n;
}

int AcquisitionSettingsWindow::getRefresh_ms()
{
	refresh_ms = ui->refresh_interval_entry->text().toInt();
	return refresh_ms;
}

QString AcquisitionSettingsWindow::getDefault_filename()
{

	default_filename = ui->default_filename_entry->text();
	return default_filename;
}

QString AcquisitionSettingsWindow::onSelectDirectoryButtonClicked()
{

	directory = QFileDialog::getExistingDirectory(this, tr("Select Directory"), QDir::homePath(), QFileDialog::ShowDirsOnly | QFileDialog::DontResolveSymlinks);
	//QString directory = "";
	//if (!directory.isEmpty())
	//{
	//	
	//}

	if (directory.isEmpty()) return save_dir;
    ui->directory_entry->setText(directory);
	this->save_dir = directory;
	return directory;
}

void AcquisitionSettingsWindow::on_single_run_button_clicked()
{
    infiniteAcquisition=ui->single_run_button->isChecked();
    ui->n_acquisitions_entry->setEnabled(!infiniteAcquisition);
    ui->t_acquisition_entry->setEnabled(!infiniteAcquisition);
}

void AcquisitionSettingsWindow::accept()
{
    if ((!infiniteAcquisition && (getAcq_t()<1 || getAcq_n()<1)) || getRefresh_ms()<1 ||
        getDefault_filename().trimmed().isEmpty() || !QFileInfo(ui->directory_entry->text()).isDir()) {
        QMessageBox::warning(this,"Check settings","Use positive times and run counts, a file prefix and an existing folder.");
        return;
    }
    save_dir=ui->directory_entry->text();
    QDialog::accept();
}
