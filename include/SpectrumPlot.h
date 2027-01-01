#pragma once
#include "Spectrum.h"
#include <QWidget>
#include <QPainter>
#include <QPainterPath>
#include <QMouseEvent>
#include <cmath>

inline QString peakName(int index, bool mock)
{
    if (!mock) return QString("ROI %1").arg(index+1);
    return index ? QStringLiteral("²¹⁴Po") : QStringLiteral("²¹⁸Po");
}

class SpectrumPlot : public QWidget {
public:
    explicit SpectrumPlot(const Spectrum &data) : spectrum(data)
    {
        setMinimumSize(570, 245);
        setMouseTracking(true);
        setCursor(Qt::CrossCursor);
    }
    bool logScale = false, mock = false;
    int first = 0, end = 1024, cursorChannel = -1;
    Region bands[2] = {regions[0], regions[1]};

private:
    const Spectrum &spectrum;
    int mouse = -1;
    void mouseMoveEvent(QMouseEvent *event) override
    {
        mouse = event->position().x();
        update();
    }
    void leaveEvent(QEvent *) override { mouse = -1; update(); }
    void paintEvent(QPaintEvent *) override
    {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setPen(QColor("#283749"));
        p.setBrush(QColor("#09121e"));
        p.drawRoundedRect(rect().adjusted(1,1,-1,-1), 10, 10);

        const QRectF box(72, 42, width()-92, height()-94);
        const auto &bins = spectrum.bins;
        const double peak = std::max<qint64>(4, *std::max_element(bins.begin()+first, bins.begin()+end));
        const double step = std::pow(10., std::floor(std::log10(peak/4)));
        const double tick = step*std::ceil(peak/(step*4));
        const int decades = std::ceil(std::log10(peak));
        const double max = logScale ? std::log10(1+std::pow(10.,decades)) : 4*tick;
        auto x = [&](int i) { return box.left()+box.width()*(i-first)/(end-first); };
        auto y = [&](double n) { return box.bottom()-box.height()*(logScale ? std::log10(1+n) : n)/max; };
        const QColor muted("#9aadc2"), grid("#1d3043");
        auto text = [&](double cx, double cy, const QString &label, QColor color) {
            p.setPen(color);
            p.drawText(QRectF(cx-80, cy-11, 160, 22), Qt::AlignCenter, label);
        };
        text(36, 20, "Counts", muted);
        text(box.center().x(), height()-14, "ADC channel", muted);
        for (int i=0; i <= (logScale ? decades+1 : 4); ++i) {
            const double n = logScale ? (i ? std::pow(10.,i-1) : 0) : tick*i;
            p.setPen(grid);
            p.drawLine(QPointF(box.left(),y(n)), QPointF(box.right(),y(n)));
            p.setPen(muted);
            p.drawText(QRectF(2,y(n)-11,62,22), Qt::AlignRight|Qt::AlignVCenter,
                       n >= 100000 ? QString::number(n,'g',3) : QLocale().toString(qint64(n)));
        }
        for (int i=first; i<end; i+=std::max(1,(end-first+7)/8)) {
            p.setPen(grid);
            p.drawLine(QPointF(x(i),box.top()), QPointF(x(i),box.bottom()));
            text(x(i),box.bottom()+15,QString::number(i),muted);
        }
        for (int i=0; i<2; ++i) {
            auto r = bands[i];
            if (r.first>r.last || r.last<first || r.first>=end) continue;
            r.first = std::max(first,r.first);
            r.last = std::min(end-1,r.last);
            const double center = x((r.first+r.last)/2);
            QColor color(r.color);
            text(center,20,peakName(i,mock),color);
            color.setAlpha(130);
            p.setPen(QPen(color,1,Qt::DashLine));
            p.drawLine(QPointF(center,32),QPointF(center,box.bottom()));
            color.setAlpha(22);
            p.fillRect(QRectF(x(r.first),box.top(),x(r.last+1)-x(r.first),box.height()),color);
        }
        QPainterPath path;
        path.moveTo(x(first),box.bottom());
        for (int i=first; i<end; ++i) {
            path.lineTo(x(i),y(bins[i]));
            path.lineTo(x(i+1),y(bins[i]));
        }
        path.lineTo(x(end),box.bottom());
        QLinearGradient fill(box.topLeft(),box.bottomLeft());
        fill.setColorAt(0,QColor(66,217,255,140));
        fill.setColorAt(1,QColor(41,189,255,24));
        p.fillPath(path,fill);
        p.strokePath(path,QPen(QColor("#5ad7ff"),1.4));
        if (cursorChannel>=first && cursorChannel<end) {
            p.setPen(QPen(QColor("#5ce6b8"),1,Qt::DashLine));
            p.drawLine(QPointF(x(cursorChannel),box.top()),QPointF(x(cursorChannel),box.bottom()));
        }
        if (mouse>=box.left() && mouse<box.right()) {
            int channel = first + int((mouse-box.left())*(end-first)/box.width());
            p.setPen(Qt::white);
            p.drawLine(mouse,box.top(),mouse,box.bottom());
            text(width()-98,20,QString("Ch %1 · %2 counts").arg(channel).arg(QLocale().toString(bins[channel])),Qt::white);
        }
    }
};

