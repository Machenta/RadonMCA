#include "Dashboard.h"
#include "SpectrumPlot.h"
#include "AnalysisWindow.h"
#include <QButtonGroup>
#include <QComboBox>
#include <QDateTime>
#include <QFileDialog>
#include <QGridLayout>
#include <QLabel>
#include <QMouseEvent>
#include <QPainter>
#include <QPainterPath>
#include <QPushButton>
#include <QSaveFile>
#include <QProcess>
#include <QCoreApplication>
#include <cmath>

namespace {
QString number(qint64 n) { return QLocale(QLocale::English).toString(n); }
}

Dashboard::Dashboard(bool mock)
{
    setWindowTitle("RadonMCA");
    resize(1000, 780);
    auto panel = new QWidget;
    setCentralWidget(panel);
    auto layout = new QVBoxLayout(panel);
    layout->setContentsMargins(23,18,23,18);
    layout->setSpacing(13);
    auto row = [&] {
        auto line = new QHBoxLayout;
        layout->addLayout(line);
        return line;
    };
    auto label = [](QString s, const char *role = "") {
        auto l = new QLabel(s);
        l->setProperty("role",role);
        return l;
    };
    auto header = row();
    QPixmap mark(35,30);
    mark.fill(Qt::transparent);
    QPainter painter(&mark);
    painter.setRenderHint(QPainter::Antialiasing);
    painter.setPen(QPen(QColor("#61d9ff"),3,Qt::SolidLine,Qt::RoundCap));
    int bar = 2;
    for (int top : {21,15,6,18,2,12}) {
        painter.drawLine(bar,26,bar,top);
        bar+=6;
    }
    painter.end();
    auto icon = new QLabel;
    icon->setPixmap(mark);
    header->addWidget(icon);
    auto logo = label(QStringLiteral("Radon<span style='color:#61d9ff'>MCA</span>"));
    logo->setStyleSheet("font-size:23px;font-weight:bold");
    header->addWidget(logo);
    header->addStretch();
    status = label("");
    header->addWidget(status);
    source = new QComboBox;
    source->setObjectName("source");
    source->addItems({"Serial detector","Mock · Rock sample","Mock · Background"});
    source->setCurrentIndex(mock ? 1 : 0);
    header->addWidget(source);
    configure = new QPushButton("Device setup");
    header->addWidget(configure);
    auto classic = new QPushButton("Timed runs…");
    classic->setToolTip("Open a separate acquisition window for serial hardware");
    header->addWidget(classic);
    connect(classic,&QPushButton::clicked,this,[this] {
        if (!QProcess::startDetached(QCoreApplication::applicationFilePath(),{"--classic"}))
            QMessageBox::warning(this,"Timed runs","Could not open the acquisition window.");
    });
    auto frame = new QFrame;
    frame->setObjectName("metrics");
    layout->addWidget(frame);
    auto grid = new QGridLayout(frame);
    QStringList captions{"Live time","Total counts","Mean rate","Peak counts · net"};
    for (int i=0;i<4;++i) {
        grid->setColumnStretch(i,1);
        grid->addWidget(label(captions[i],"muted"),0,i);
        values[i] = label("","value");
        grid->addWidget(values[i],1,i);
    }
    values[1]->setObjectName("total");
    values[0]->setObjectName("elapsed");
    auto toolbar = row();
    toolbar->addWidget(label("Alpha spectrum","title"));
    toolbar->addStretch();
    auto range = new QComboBox;
    range->addItems({"Full range","Peak region"});
    toolbar->addWidget(range);
    auto linear = new QPushButton("Linear");
    auto log = new QPushButton("Log");
    auto scales = new QButtonGroup(this);
    for (auto button : {linear,log}) {
        button->setCheckable(true);
        scales->addButton(button);
        toolbar->addWidget(button);
    }
    linear->setChecked(true);
    plot = new SpectrumPlot(spectrum);
    layout->addWidget(plot,1);
    connect(range,&QComboBox::currentIndexChanged,this,[this](int i){ plot->first=i?320:0; plot->end=i?768:1024; plot->update(); });
    connect(log,&QPushButton::toggled,this,[this](bool on){ plot->logScale=on; plot->update(); });
    auto controls = row();
    play = new QPushButton;
    play->setObjectName("play");
    auto clear = new QPushButton("Reset");
    clear->setObjectName("reset");
    auto exportFile = new QPushButton("Export CSV");
    auto analysis = new QPushButton("Analysis…");
    for (auto button : {play,clear,exportFile,analysis}) controls->addWidget(button);
    controls->addStretch();
    speeds = new QWidget;
    auto speedBar = new QHBoxLayout(speeds);
    speedBar->setContentsMargins(0,0,0,0);
    speedBar->addWidget(label("Speed","muted"));
    auto group = new QButtonGroup(this);
    for (int factor : {1,10,60,600}) {
        auto button = new QPushButton(QString::number(factor)+"×");
        button->setCheckable(true);
        group->addButton(button,factor);
        button->setChecked(speed==factor);
        speedBar->addWidget(button);
    }
    controls->addWidget(speeds);
    auto peaks = row();
    peaks->addWidget(label("Peak analysis","title"));
    peaks->addStretch();
    peaks->addWidget(label("Linear background subtraction","muted"));
    auto table = new QGridLayout;
    layout->addLayout(table);
    table->setVerticalSpacing(9);
    QStringList columns{"Region","Channels","Gross","Background","Net"};
    for (int i=0;i<5;++i) {
        table->setColumnStretch(i,1);
        table->addWidget(label(columns[i],"muted"),0,i,i?Qt::AlignRight:Qt::AlignLeft);
    }
    for (int i=0;i<2;++i) {
        names[i]=label("");
        names[i]->setStyleSheet(QString("font-weight:bold;color:%1").arg(regions[i].color));
        table->addWidget(names[i],i+1,0);
        table->addWidget(label(QString("%1 – %2").arg(regions[i].first).arg(regions[i].last)),i+1,1,Qt::AlignRight);
        for (int j=0;j<3;++j) {
            counts[i][j]=label("");
            table->addWidget(counts[i][j],i+1,j+2,Qt::AlignRight);
        }
    }
    note = label("","muted");
    layout->addWidget(note);
    connect(group,&QButtonGroup::idClicked,this,[this](int factor){ advance(); speed=factor; refresh(); });
    connect(play,&QPushButton::clicked,this,&Dashboard::toggle);
    connect(clear,&QPushButton::clicked,this,&Dashboard::reset);
    connect(exportFile,&QPushButton::clicked,this,&Dashboard::save);
    connect(analysis,&QPushButton::clicked,this,[this] {
        auto window = new AnalysisWindow(&metrics,this,&spectrum,source->currentText());
        window->setAttribute(Qt::WA_DeleteOnClose);
        window->show();
    });
    connect(source,&QComboBox::currentIndexChanged,this,&Dashboard::changeSource);
    connect(configure,&QPushButton::clicked,this,[this] {
        if (device.settings->exec()==QDialog::Accepted) {
            device.closeSerialPort();
            reset();
        }
    });
    connect(&device,&Device::newDataReceived,this,[this](const QVector<int> &batch) {
        if (running && !detector)
            for (int channel : batch) spectrum.record(channel);
    });
    connect(device.serial,&QSerialPort::errorOccurred,this,[this](QSerialPort::SerialPortError error) {
        if (error==QSerialPort::ResourceError && running && !detector) {
            advance();
            running=false;
            device.closeSerialPort();
            refresh();
            note->setText("Serial connection lost. Check the detector before resuming.");
        }
    });
    connect(&timer,&QTimer::timeout,this,[this]{ if (running) { advance(); refresh(); } });
    changeSource(source->currentIndex());
    if (mock) {
        detector->advance(spectrum,120);
        refresh();
    }
    timer.start(150);
}

void Dashboard::changeSource(int index)
{
    running = false;
    if (device.serial->isOpen()) device.closeSerialPort();
    detector.reset();
    if (index) detector.emplace(index==1);
    plot->mock = index != 0;
    speeds->setVisible(index!=0);
    configure->setVisible(index==0);
    running = index!=0;
    reset();
}

void Dashboard::reset()
{
    spectrum = {};
    if (device.serial->isOpen()) device.clearSerialBuffer();
    started = running ? QDateTime::currentDateTime().toString(Qt::ISODate) : QString();
    clock.start();
    refresh();
}

void Dashboard::advance()
{
    if (!running) return;
    const double seconds = clock.nsecsElapsed()/1e9;
    clock.restart();
    if (detector) detector->advance(spectrum,seconds*speed);
    else spectrum.seconds += seconds;
}

void Dashboard::toggle()
{
    if (running) {
        advance();
        running=false;
    } else {
        if (!detector) {
            if (!device.serial->isOpen()) device.openSerialPort();
            if (!device.serial->isOpen()) {
                QMessageBox::warning(this,"Serial detector",device.serial->errorString());
                return;
            }
            device.clearSerialBuffer();
        }
        if (started.isEmpty()) started=QDateTime::currentDateTime().toString(Qt::ISODate);
        clock.start();
        running=true;
    }
    refresh();
}

void Dashboard::refresh()
{
    const bool idle = started.isEmpty();
    configure->setEnabled(!running);
    status->setText(running ? "●  Acquiring  " : idle ? "○  Idle  " : "●  Paused  ");
    status->setStyleSheet(running ? "color:#5ce6b8" : "color:#ffc270");
    play->setText(running ? "Ⅱ   Pause" : idle ? "Start" : "Resume");
    note->setText(detector ? "Simulated data only   ·   1,024 channels   ·   Changing source clears the spectrum"
                          : "Serial input   ·   1,024 channels   ·   Changing source or device settings clears the spectrum");
    const qint64 t = spectrum.seconds;
    values[0]->setText(QString("%1:%2:%3").arg(t/3600,2,10,QChar('0')).arg(t/60%60,2,10,QChar('0')).arg(t%60,2,10,QChar('0')));
    values[1]->setText(number(spectrum.total));
    values[2]->setText(QString::number(spectrum.seconds ? spectrum.total/spectrum.seconds : 0,'f',1)+" cps");
    qint64 net=0;
    for (int i=0;i<2;++i) {
        const auto peak=spectrum.analyze(regions[i]);
        names[i]->setText("●  "+peakName(i,plot->mock));
        counts[i][0]->setText(number(peak.gross));
        counts[i][1]->setText(number(peak.background));
        counts[i][2]->setText(number(peak.net()));
        net+=peak.net();
    }
    values[3]->setText(number(net));
    plot->update();
}

void Dashboard::save()
{
    const auto path=QFileDialog::getSaveFileName(this,"Export spectrum",
        detector ? "RadonMCA-mock.csv" : "RadonMCA.csv","Spectrum (*.csv)");
    if (path.isEmpty()) return;
    advance();
    const auto data=spectrum.csv(source->currentText(),started).toUtf8();
    QSaveFile file(path);
    if (!file.open(QIODevice::WriteOnly) || file.write(data)!=data.size() || !file.commit())
        QMessageBox::warning(this,"Export failed",file.errorString());
    else metrics.save_folder_name=QFileInfo(path).absolutePath();
}
