"""Отрисовка карты: северный (ромб) и южный (квадрат) стили."""
from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget

from ..vargas import PLANETS, SIGNS, SIGNS_SHORT, fmt_deg
from . import theme

NORTH, SOUTH = "north", "south"

# Северный стиль: дом -> (центр текста, бокс для планет, позиция номера знака), всё в долях стороны
_N_HOUSES = {
    1: ((0.5, 0.25), (0.32, 0.09, 0.36, 0.27), (0.5, 0.44)),
    2: ((0.25, 0.08), (0.11, 0.012, 0.28, 0.135), (0.25, 0.205)),
    3: ((0.08, 0.25), (0.008, 0.11, 0.16, 0.28), (0.2, 0.25)),
    4: ((0.25, 0.5), (0.07, 0.36, 0.36, 0.28), (0.44, 0.5)),
    5: ((0.08, 0.75), (0.008, 0.61, 0.16, 0.28), (0.2, 0.75)),
    6: ((0.25, 0.92), (0.11, 0.853, 0.28, 0.135), (0.25, 0.795)),
    7: ((0.5, 0.75), (0.32, 0.64, 0.36, 0.27), (0.5, 0.56)),
    8: ((0.75, 0.92), (0.61, 0.853, 0.28, 0.135), (0.75, 0.795)),
    9: ((0.92, 0.75), (0.832, 0.61, 0.16, 0.28), (0.8, 0.75)),
    10: ((0.75, 0.5), (0.57, 0.36, 0.36, 0.28), (0.56, 0.5)),
    11: ((0.92, 0.25), (0.832, 0.11, 0.16, 0.28), (0.8, 0.25)),
    12: ((0.75, 0.08), (0.61, 0.012, 0.28, 0.135), (0.75, 0.205)),
}
# Южный стиль: знак -> (строка, столбец)
_S_CELLS = {11: (0, 0), 0: (0, 1), 1: (0, 2), 2: (0, 3), 3: (1, 3), 4: (2, 3),
            5: (3, 3), 6: (3, 2), 7: (3, 1), 8: (3, 0), 9: (2, 0), 10: (1, 0)}


class ChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.positions = []
        self.style = NORTH
        self.show_degrees = True
        self.caption = ""
        self.setMinimumSize(320, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

    def sizeHint(self):
        return QSize(520, 520)

    def set_data(self, positions, caption: str = ""):
        self.positions = positions
        self.caption = caption
        self._update_tooltip()
        self.update()

    def set_style(self, style: str):
        self.style = style
        self.update()

    def set_show_degrees(self, on: bool):
        self.show_degrees = on
        self.update()

    def _update_tooltip(self):
        lines = [f"<b>{self.caption}</b>"] if self.caption else []
        for p in self.positions:
            name = PLANETS[p.pid][0]
            r = " (R)" if p.retro and p.pid not in (7, 8) else ""
            lines.append(f"{name}{r}: {SIGNS[p.sign]} {fmt_deg(p.deg)}")
        self.setToolTip("<br>".join(lines))

    # ---------- рисование ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        side = min(self.width(), self.height()) - 8
        r = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        p.fillRect(r, QColor(theme.PANEL))
        if self.style == NORTH:
            self._paint_north(p, r)
        else:
            self._paint_south(p, r)
        p.setPen(QPen(QColor(theme.BLOOD), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(r)
        p.end()

    def _asc_sign(self):
        for pos in self.positions:
            if pos.pid == "L":
                return pos.sign
        return 0

    def _items(self, sign):
        return [pos for pos in self.positions if pos.sign == sign]

    def _paint_north(self, p: QPainter, r: QRectF):
        def P(x, y):
            return QPointF(r.x() + x * r.width(), r.y() + y * r.height())
        asc = self._asc_sign()
        # подсветка дома Лагны
        diamond = QPolygonF([P(0.5, 0), P(0.75, 0.25), P(0.5, 0.5), P(0.25, 0.25)])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(163, 18, 26, 38))
        p.drawPolygon(diamond)
        # линии
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#3d3d42"), 1.3))
        p.drawLine(P(0, 0), P(1, 1))
        p.drawLine(P(1, 0), P(0, 1))
        p.drawPolygon(QPolygonF([P(0.5, 0), P(1, 0.5), P(0.5, 1), P(0, 0.5)]))
        num_font = theme.head_font(max(7.0, r.width() / 52))
        for house, (_c, box, num) in _N_HOUSES.items():
            sign = (asc + house - 1) % 12
            p.setFont(num_font)
            p.setPen(QColor(theme.BLOOD_HI if house == 1 else theme.ASH))
            npt = P(*num)
            p.drawText(QRectF(npt.x() - 15, npt.y() - 9, 30, 18), Qt.AlignmentFlag.AlignCenter, str(sign + 1))
            bx = QRectF(P(box[0], box[1]), P(box[0] + box[2], box[1] + box[3]))
            self._draw_items(p, bx, self._items(sign), r.width())

    def _paint_south(self, p: QPainter, r: QRectF):
        cw, ch = r.width() / 4, r.height() / 4
        asc = self._asc_sign()
        p.setPen(QPen(QColor("#3d3d42"), 1.3))
        for sign, (row, col) in _S_CELLS.items():
            cell = QRectF(r.x() + col * cw, r.y() + row * ch, cw, ch)
            if sign == asc:
                p.fillRect(cell, QColor(163, 18, 26, 38))
                p.setPen(QPen(QColor(theme.BLOOD_HI), 1.6))
                p.drawLine(cell.topLeft() + QPointF(0, ch * 0.22), cell.topLeft() + QPointF(cw * 0.22, 0))
                p.setPen(QPen(QColor("#3d3d42"), 1.3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(cell)
            p.setFont(theme.head_font(max(6.5, r.width() / 62)))
            p.setPen(QColor(theme.BLOOD_HI if sign == asc else theme.ASH))
            p.drawText(cell.adjusted(4, 2, -5, -2), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                       SIGNS_SHORT[sign])
            p.setPen(QPen(QColor("#3d3d42"), 1.3))
            self._draw_items(p, cell.adjusted(4, 4, -4, -14), self._items(sign), r.width())
        # центр
        center = QRectF(r.x() + cw, r.y() + ch, cw * 2, ch * 2)
        p.fillRect(center, QColor(theme.BG2))
        p.setPen(QColor(theme.BONE))
        p.setFont(theme.head_font(max(9.0, r.width() / 30)))
        p.drawText(center.adjusted(8, 8, -8, -8), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                   self.caption)

    def _draw_items(self, p: QPainter, box: QRectF, items, side: float):
        if not items:
            return
        size = max(7.5, side / 40)
        while True:
            f_main = theme.head_font(size)
            f_small = QFont(f_main)
            f_small.setPointSizeF(size * 0.68)
            fm, fs = QFontMetricsF(f_main), QFontMetricsF(f_small)
            chips = []
            for it in items:
                abbr = PLANETS[it.pid][1]
                retro = it.retro and it.pid not in (7, 8)
                deg = f"{int(it.deg)}°" if self.show_degrees else ""
                w = fm.horizontalAdvance(abbr) + (fs.horizontalAdvance("R") + 1 if retro else 0)
                w = max(w, fs.horizontalAdvance(deg)) + size * 0.7
                chips.append((it, abbr, retro, deg, w))
            line_h = fm.height() + (fs.height() * 0.85 if self.show_degrees else 0)
            rows, cur, cur_w = [], [], 0.0
            for c in chips:
                if cur and cur_w + c[4] > box.width():
                    rows.append(cur); cur, cur_w = [], 0.0
                cur.append(c); cur_w += c[4]
            if cur:
                rows.append(cur)
            total_h = len(rows) * line_h
            if (total_h <= box.height() and all(sum(c[4] for c in row) <= box.width() + 1 for row in rows)) or size <= 6:
                break
            size -= 0.5
        y = box.center().y() - total_h / 2
        for row in rows:
            row_w = sum(c[4] for c in row)
            x = box.center().x() - row_w / 2
            for it, abbr, retro, deg, w in row:
                cx = x + w / 2
                aw = fm.horizontalAdvance(abbr) + (fs.horizontalAdvance("R") + 1 if retro else 0)
                ax = cx - aw / 2
                p.setFont(f_main)
                p.setPen(QColor(theme.PLANET_COLORS.get(it.pid, theme.BONE)))
                p.drawText(QPointF(ax, y + fm.ascent()), abbr)
                if retro:
                    p.setFont(f_small)
                    p.setPen(QColor(theme.BLOOD_HI))
                    p.drawText(QPointF(ax + fm.horizontalAdvance(abbr) + 1, y + fs.ascent()), "R")
                if deg:
                    p.setFont(f_small)
                    p.setPen(QColor(theme.BONE_DIM))
                    p.drawText(QPointF(cx - fs.horizontalAdvance(deg) / 2, y + fm.height() + fs.ascent() * 0.85), deg)
                x += w
            y += line_h
