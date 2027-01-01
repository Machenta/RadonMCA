#include "AnalysisWindow.h"
#include "Metrics.h"
#include "SpectrumPlot.h"
#include <QCollator>
#include <QComboBox>
#include <QFileDialog>
#include <QFormLayout>
#include <QGroupBox>
#include <QLabel>
#include <QLineEdit>
#include <QPushButton>
#include <QSlider>
#include <QSpinBox>
#include <QTabBar>

AnalysisWindow::AnalysisWindow(Metrics *metrics, QWidget *parent, const Spectrum *snapshot, QString source)
    : QMainWindow(parent), metrics(metrics)
{
    setWindowTitle("RadonMCA · Spectrum analysis");
    resize(1000,780);
    auto panel = new QWidget;
    setCentralWidget(panel);
    auto layout = new QVBoxLayout(panel);
    layout->setContentsMargins(20,16,20,16);
    layout->setSpacing(10);
    auto header = new QHBoxLayout;
    layout->addLayout(header);
    auto title = new QLabel("Spectrum analysis");
    title->setProperty("role","heading");
    header->addWidget(title);
    header->addStretch();
    tabs = new QTabBar;
    tabs->setDrawBase(false);
    tabs->addTab("Individual");
    tabs->addTab("Accumulated");
    header->addWidget(tabs);
    auto open = new QPushButton("Open folder…");
    open->setProperty("primary",true);
    header->addWidget(open);
    auto done = new QPushButton("Close");
    header->addWidget(done);
    connect(done,&QPushButton::clicked,this,&QWidget::close);
    auto selection = new QHBoxLayout;
    layout->addLayout(selection);
    files = new QComboBox;
    files->setSizeAdjustPolicy(QComboBox::AdjustToMinimumContentsLengthWithIcon);
    selection->addWidget(files,1);
    slider = new QSlider(Qt::Horizontal);
    selection->addWidget(slider,1);
    summary = new QLabel;
    summary->setObjectName("summary");
    summary->setProperty("role","muted");
    summary->setWordWrap(true);
    summary->setTextFormat(Qt::PlainText);
    layout->addWidget(summary);
    plot = new SpectrumPlot(displayed);
    layout->addWidget(plot,1);

    auto channels = new QHBoxLayout;
    layout->addLayout(channels);
    auto spin = [](int v,int low,int high) {
        auto box = new QSpinBox;
        box->setRange(low,high);
        box->setValue(v);
        box->setKeyboardTracking(false);
        return box;
    };
    channels->addWidget(new QLabel("Channel range"));
    first=spin(0,0,1023);
    last=spin(1023,0,1023);
    channels->addWidget(first);
    channels->addWidget(new QLabel("to"));
    channels->addWidget(last);
    auto reset = new QPushButton("Full range");
    channels->addWidget(reset);
    channels->addStretch();
    auto log = new QPushButton("Log scale");
    log->setCheckable(true);
    channels->addWidget(log);
    auto bounds = new QGridLayout;
    layout->addLayout(bounds);
    const QStringList labels{"Region","First channel","Last channel","Gross    /    Background    /    Net"};
    for (int i=0;i<4;++i) bounds->addWidget(new QLabel(labels[i]),0,i);
    for (int i=0;i<2;++i) {
        auto name = new QLabel(QString("●  ROI %1").arg(i+1));
        name->setStyleSheet(QString("color:%1;font-weight:bold").arg(regions[i].color));
        bounds->addWidget(name,i+1,0);
        lower[i]=spin(regions[i].first,16,1007);
        upper[i]=spin(regions[i].last,16,1007);
        bounds->addWidget(lower[i],i+1,1);
        bounds->addWidget(upper[i],i+1,2);
        results[i]=new QLabel;
        bounds->addWidget(results[i],i+1,3);
    }
    calculator = new QWidget;
    auto inputs = new QHBoxLayout(calculator);
    inputs->setContentsMargins(0,4,0,4);
    for (auto field : {&halfLife,&volume,&background}) {
        *field=new QLineEdit;
        inputs->addWidget(*field);
        connect(*field,&QLineEdit::textChanged,this,&AnalysisWindow::refresh);
    }
    halfLife->setPlaceholderText("Half-life");
    volume->setPlaceholderText("Volume (m³)");
    background->setPlaceholderText("Background activity");
    for (auto &value : activity) {
        value=new QLabel;
        inputs->addWidget(value);
    }
    layout->addWidget(calculator);
    notice=new QLabel;
    notice->setProperty("role","muted");
    notice->setWordWrap(true);
    layout->addWidget(notice);
    connect(open,&QPushButton::clicked,this,[this] {
        auto path=QFileDialog::getExistingDirectory(this,"Open spectrum folder",this->metrics->save_folder_name);
        if (!path.isEmpty()) loadDirectory(path);
    });
    connect(slider,&QSlider::valueChanged,files,&QComboBox::setCurrentIndex);
    connect(files,&QComboBox::currentIndexChanged,slider,&QSlider::setValue);
    connect(files,&QComboBox::currentIndexChanged,this,&AnalysisWindow::refresh);
    connect(tabs,&QTabBar::currentChanged,this,&AnalysisWindow::refresh);
    connect(log,&QPushButton::toggled,this,[this](bool on){ plot->logScale=on; plot->update(); });
    connect(reset,&QPushButton::clicked,this,[this]{ first->setValue(0); last->setValue(1023); });
    for (auto box : {first,last,lower[0],lower[1],upper[0],upper[1]})
        connect(box,&QSpinBox::valueChanged,this,&AnalysisWindow::refresh);
    if (snapshot) records.append({*snapshot,"Acquisition snapshot",source,{},{}});
    populate();
}

void AnalysisWindow::loadDirectory(const QString &path)
{
    auto entries=QDir(path).entryInfoList({"*.csv"},QDir::Files);
    QCollator collator;
    collator.setNumericMode(true);
    std::sort(entries.begin(),entries.end(),[&](const auto &a,const auto &b){
        return collator.compare(a.fileName(),b.fileName())<0;
    });
    QVector<Record> loaded;
    for (const auto &entry : entries) {
        QFile file(entry.absoluteFilePath());
        if (!file.open(QFile::ReadOnly|QFile::Text)) continue;
        Record record;
        record.name=entry.fileName();
        QTextStream in(&file);
        int n=0;
        while (!in.atEnd()) {
            const QString line=in.readLine().trimmed();
            if (line.isEmpty()) continue;
            const auto value=line.section(':',1).trimmed();
            if (!n && line.contains(':')) {
                if (line.startsWith("Source:")) record.source=value;
                if (line.startsWith("Start time:")) record.started=value;
                if (line.startsWith("Preset time")) record.preset=line;
                if (line.startsWith("Elapsed time:")) record.data.seconds=value.toDouble();
                if (line[0].isDigit()) record.started+=" "+line;
                continue;
            }
            bool ok;
            const auto count=line.toLongLong(&ok);
            if (!ok || count<0 || count>INT_MAX || n==1024) { n=-1; break; }
            record.data.bins[n++]=count;
            record.data.total+=count;
        }
        if (n==1024) loaded.append(record);
    }
    if (loaded.isEmpty()) {
        notice->setText("No valid spectra found. Choose a folder with 1,024 counts per CSV file.");
        return;
    }
    records=std::move(loaded);
    metrics->save_folder_name=path;
    populate();
    if (entries.size()!=records.size())
        notice->setText(QString("Skipped %1 invalid or unreadable files.").arg(entries.size()-records.size()));
}

void AnalysisWindow::populate()
{
    const QSignalBlocker block(files);
    files->clear();
    sum={};
    for (const auto &r : records) {
        files->addItem(r.name);
        sum.seconds+=r.data.seconds;
        sum.total+=r.data.total;
        for (int i=0;i<1024;++i) sum.bins[i]+=r.data.bins[i];
    }
    slider->setRange(0,std::max(0,int(records.size())-1));
    slider->setValue(0);
    refresh();
}

void AnalysisWindow::refresh()
{
    const bool combined=tabs->currentIndex()==1;
    files->setEnabled(!combined && !records.isEmpty());
    slider->setEnabled(!combined && records.size()>1);
    calculator->setVisible(combined);
    const auto index=files->currentIndex();
    QStringList details;
    if (index<0) details<<"Open a folder of exported CSV spectra to begin.";
    else {
        const auto &r=records[index];
        displayed=combined?sum:r.data;
        if (combined) details<<QString("%1 spectra").arg(records.size());
        else for (const auto &item : {r.source,r.started,r.preset}) if (!item.isEmpty()) details<<item;
        details<<QString("%1 counts").arg(QLocale().toString(displayed.total))
               <<QString("%1 s").arg(displayed.seconds,0,'f',2);
    }
    summary->setText(details.join("    ·    "));
    const bool rangeOk=first->value()<=last->value();
    if (rangeOk) { plot->first=first->value(); plot->end=last->value()+1; }
    QString hint=combined ? "Legacy activity calculation is experimental and uncalibrated. Do not use for concentration measurements."
                          : "Each region needs 16 channels on either side for linear background subtraction.";
    for (int i=0;i<2;++i) {
        auto &band=plot->bands[i];
        band.first=lower[i]->value();
        band.last=upper[i]->value();
        results[i]->setText("—");
        activity[i]->setText(QString("ROI %1   —").arg(i+1));
        if (band.last<band.first) { hint="First channel must not exceed last channel."; continue; }
        if (index<0) continue;
        const auto peak=displayed.analyze(band);
        results[i]->setText(QString("%L1    /    %L2    /    %L3").arg(peak.gross).arg(peak.background).arg(peak.net()));
        bool ok;
        const double bg=background->text().toDouble(&ok);
        const double life=halfLife->text().toDouble(), v=volume->text().toDouble();
        if (ok && life>0 && v>0) {
            const double estimate=life*peak.net()/v-bg;
            if (std::isfinite(estimate)) activity[i]->setText(QString("ROI %1   %2").arg(i+1).arg(estimate,0,'g',5));
        }
    }
    notice->setText(rangeOk?hint:"Invalid channel range. Showing the last valid range.");
    plot->update();
}
