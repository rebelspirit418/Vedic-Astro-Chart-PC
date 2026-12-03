"""Главное окно программы."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QDate, QDateTime, QStringListModel, Qt, QTime, QTimer
from PyQt6.QtGui import QAction, QColor, QKeySequence
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QCompleter, QDateEdit,
                             QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout,
                             QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
                             QScrollArea, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem,
                             QTabWidget, QTimeEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                             QWidget)

from .. import places
from ..engine import BirthData, Horoscope, library_version
from ..vargas import (AYANAMSAS, MAX_VARGA, NAKSHATRAS, PLANET_ORDER, PLANETS, SIGN_LORDS, SIGNS,
                      SIGNS_SHORT, VARGAS, dignity, fmt_deg, varga_desc, varga_title)
from . import theme
from .chart_widget import NORTH, SOUTH, ChartWidget

APP_NAME = "Vedic Astro Chart"


def data_dir() -> Path:
    docs = Path.home() / "Documents"
    d = (docs if docs.exists() else Path.home()) / "VedicAstro"
    d.mkdir(parents=True, exist_ok=True)
    return d


def section(text: str) -> QLabel:
    lab = QLabel(text.upper())
    lab.setObjectName("section")
    return lab


def panel() -> QFrame:
    f = QFrame()
    f.setObjectName("panel")
    return f


def item(text: str, color: str | None = None, center: bool = False, tip: str | None = None) -> QTableWidgetItem:
    it = QTableWidgetItem(text)
    it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
    if color:
        it.setForeground(QColor(color))
    if center:
        it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    if tip:
        it.setToolTip(tip)
    return it


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.horo: Horoscope | None = None
        self.current_factor = 9
        self.saved_file = data_dir() / "charts.json"
        self.saved: list[dict] = self._load_saved()
        self._city_results: list[places.City] = []
        self._build_ui()
        self._build_menu()
        self._set_now()
        QTimer.singleShot(0, self.calculate)

    # ================= UI =================
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        lay = QHBoxLayout(root)
        lay.setContentsMargins(10, 10, 10, 6)
        lay.setSpacing(10)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        lay.addWidget(splitter)

        splitter.addWidget(self._build_left())
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_charts_tab(), "КАРТЫ")
        self.tabs.addTab(self._build_planets_tab(), "ПЛАНЕТЫ")
        self.tabs.addTab(self._build_all_vargas_tab(), "ВСЕ ВАРГИ")
        self.tabs.addTab(self._build_dasha_tab(), "ДАШИ")
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([400, 1040])
        self.statusBar().showMessage("Готово")

    def _build_left(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(392)
        scroll.setMaximumWidth(460)
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(10)

        # --- данные рождения ---
        p1 = panel()
        f = QFormLayout(p1)
        f.setContentsMargins(14, 12, 14, 14)
        f.setVerticalSpacing(8)
        f.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        f.addRow(section("Данные рождения"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Имя")
        f.addRow("Имя", self.name_edit)
        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setMinimumDate(QDate(1800, 1, 1))
        self.date_edit.setMaximumDate(QDate(2399, 12, 31))
        f.addRow("Дата", self.date_edit)
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm:ss")
        f.addRow("Время", self.time_edit)

        self.city_edit = QLineEdit()
        self.city_edit.setPlaceholderText("Начните вводить город…")
        self.city_model = QStringListModel()
        comp = QCompleter(self.city_model, self)
        comp.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        comp.setMaxVisibleItems(12)
        comp.activated[str].connect(self._city_chosen)
        comp.popup().setStyleSheet(f"background:{theme.PANEL2}; border:1px solid {theme.BLOOD};")
        self.city_edit.setCompleter(comp)
        self._city_timer = QTimer(self, singleShot=True, interval=180)
        self._city_timer.timeout.connect(self._search_city)
        self.city_edit.textEdited.connect(lambda _: self._city_timer.start())
        f.addRow("Город", self.city_edit)

        self.lat_spin = QDoubleSpinBox(decimals=4, minimum=-90, maximum=90)
        self.lon_spin = QDoubleSpinBox(decimals=4, minimum=-180, maximum=180)
        for sp in (self.lat_spin, self.lon_spin):
            sp.setMinimumWidth(0)
            sp.setToolTip("Широта (+ север) / долгота (+ восток)")
        coords = QHBoxLayout()
        coords.addWidget(self.lat_spin)
        coords.addWidget(self.lon_spin)
        f.addRow("Коорд.", coords)

        self.tz_spin = QDoubleSpinBox(decimals=2, minimum=-12, maximum=14, singleStep=0.25)
        self.tz_spin.setPrefix("UTC ")
        self.tz_auto = QCheckBox("авто")
        self.tz_auto.setChecked(True)
        self.tz_auto.setToolTip("Определять пояс и летнее время по координатам и дате")
        self.tz_auto.toggled.connect(lambda on: (self.tz_spin.setEnabled(not on), self._update_tz()))
        self.tz_spin.setEnabled(False)
        tz = QHBoxLayout()
        tz.addWidget(self.tz_spin, 1)
        tz.addWidget(self.tz_auto)
        f.addRow("Пояс", tz)
        self.tz_hint = QLabel("")
        self.tz_hint.setObjectName("hint")
        self.tz_hint.setWordWrap(True)
        f.addRow(self.tz_hint)
        for w in (self.date_edit, self.time_edit):
            w.dateTimeChanged.connect(lambda _: self._update_tz())
        self.lat_spin.valueChanged.connect(lambda _: self._update_tz())
        self.lon_spin.valueChanged.connect(lambda _: self._update_tz())

        self.calc_btn = QPushButton("ПОСТРОИТЬ")
        self.calc_btn.setObjectName("primary")
        self.calc_btn.setShortcut(QKeySequence("Ctrl+Return"))
        self.calc_btn.clicked.connect(self.calculate)
        f.addRow(self.calc_btn)
        now_btn = QPushButton("Сейчас")
        now_btn.setToolTip("Подставить текущие дату и время")
        now_btn.clicked.connect(lambda: (self._set_now(keep_place=True), self.calculate()))
        f.addRow(now_btn)
        v.addWidget(p1)

        # --- настройки ---
        p2 = panel()
        f2 = QFormLayout(p2)
        f2.setContentsMargins(14, 12, 14, 14)
        f2.setVerticalSpacing(8)
        f2.addRow(section("Настройки"))
        self.style_combo = QComboBox()
        self.style_combo.addItem("Северный (ромб)", NORTH)
        self.style_combo.addItem("Южный (квадрат)", SOUTH)
        self.style_combo.currentIndexChanged.connect(self._style_changed)
        f2.addRow("Стиль карты", self.style_combo)
        self.ayan_combo = QComboBox()
        for key, name in AYANAMSAS:
            self.ayan_combo.addItem(name, key)
        self.ayan_combo.currentIndexChanged.connect(lambda _: self.calculate())
        f2.addRow("Аянамша", self.ayan_combo)
        self.deg_check = QCheckBox("Показывать градусы на карте")
        self.deg_check.setChecked(True)
        self.deg_check.toggled.connect(self._deg_toggled)
        f2.addRow(self.deg_check)
        v.addWidget(p2)

        # --- сохранённые ---
        p3 = panel()
        v3 = QVBoxLayout(p3)
        v3.setContentsMargins(14, 12, 14, 14)
        v3.addWidget(section("Сохранённые карты"))
        self.saved_list = QListWidget()
        self.saved_list.setMinimumHeight(150)
        self.saved_list.itemDoubleClicked.connect(self._open_saved)
        v3.addWidget(self.saved_list)
        row = QHBoxLayout()
        b_save = QPushButton("Сохранить")
        b_save.clicked.connect(self._save_current)
        b_open = QPushButton("Открыть")
        b_open.clicked.connect(lambda: self._open_saved(self.saved_list.currentItem()))
        b_del = QPushButton("Удалить")
        b_del.clicked.connect(self._delete_saved)
        for b in (b_save, b_open, b_del):
            row.addWidget(b)
        v3.addLayout(row)
        hint = QLabel(f"Файл: {self.saved_file}")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        v3.addWidget(hint)
        v.addWidget(p3)
        v.addStretch(1)
        self._refresh_saved()
        scroll.setWidget(box)
        return scroll

    def _build_charts_tab(self) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(10, 10, 10, 10)
        h.setSpacing(12)

        left = QVBoxLayout()
        left.addWidget(section("Варги"))
        self.varga_list = QListWidget()
        self.varga_list.setFixedWidth(250)
        for f, name, desc in VARGAS:
            it = QListWidgetItem(f"D{f:<4} {name}")
            it.setData(Qt.ItemDataRole.UserRole, f)
            it.setToolTip(desc)
            self.varga_list.addItem(it)
        self.varga_list.currentItemChanged.connect(self._varga_selected)
        left.addWidget(self.varga_list, 1)
        left.addWidget(section("Любая D-N"))
        cr = QHBoxLayout()
        self.custom_spin = QSpinBox(minimum=1, maximum=MAX_VARGA, value=100)
        self.custom_spin.setPrefix("D")
        self.custom_spin.setToolTip(f"Любое деление знака от D1 до D{MAX_VARGA}")
        go = QPushButton("Показать")
        go.clicked.connect(lambda: self.show_varga(self.custom_spin.value()))
        self.custom_spin.editingFinished.connect(lambda: self.show_varga(self.custom_spin.value()))
        cr.addWidget(self.custom_spin, 1)
        cr.addWidget(go)
        left.addLayout(cr)
        h.addLayout(left)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        self.chart_d1 = ChartWidget()
        self.chart_dn = ChartWidget()
        self.d1_title = QLabel(varga_title(1)); self.d1_title.setObjectName("vargaTitle")
        self.d1_desc = QLabel(varga_desc(1)); self.d1_desc.setObjectName("vargaDesc")
        self.dn_title = QLabel(""); self.dn_title.setObjectName("vargaTitle")
        self.dn_desc = QLabel(""); self.dn_desc.setObjectName("vargaDesc")
        self.dn_desc.setWordWrap(True)
        grid.addWidget(self.d1_title, 0, 0)
        grid.addWidget(self.dn_title, 0, 1)
        grid.addWidget(self.d1_desc, 1, 0)
        grid.addWidget(self.dn_desc, 1, 1)
        grid.addWidget(self.chart_d1, 2, 0)
        grid.addWidget(self.chart_dn, 2, 1)
        grid.setRowStretch(2, 1)
        bottom = QHBoxLayout()
        self.info_label = QLabel("")
        self.info_label.setObjectName("hint")
        bottom.addWidget(self.info_label, 1)
        png = QPushButton("Сохранить картинку")
        png.clicked.connect(self._export_png)
        bottom.addWidget(png)
        grid.addLayout(bottom, 3, 0, 1, 2)
        h.addLayout(grid, 1)
        return w

    def _build_planets_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(10, 10, 10, 10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Варга:"))
        self.pl_varga = QComboBox()
        for f, name, _ in VARGAS:
            self.pl_varga.addItem(varga_title(f), f)
        self.pl_varga.currentIndexChanged.connect(lambda _: self._fill_planets())
        top.addWidget(self.pl_varga)
        top.addStretch(1)
        v.addLayout(top)
        cols = ["Планета", "Знак", "Градус", "Накшатра", "Пада", "Упр. накш.", "Упр. знака", "Достоинство", "Ретро"]
        self.pl_table = QTableWidget(0, len(cols))
        self.pl_table.setHorizontalHeaderLabels([c.upper() for c in cols])
        self._setup_table(self.pl_table, stretch=False)
        hh = self.pl_table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setMinimumSectionSize(90)
        hh.setStretchLastSection(True)
        v.addWidget(self.pl_table, 1)
        self.pl_hint = QLabel("")
        self.pl_hint.setObjectName("hint")
        v.addWidget(self.pl_hint)
        return w

    def _build_all_vargas_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(10, 10, 10, 10)
        hint = QLabel("Знак каждой планеты во всех варгах. Красным отмечена варготтама "
                      "(тот же знак, что в D1). Двойной щелчок по столбцу открывает карту.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        v.addWidget(hint)
        factors = [f for f, _, _ in VARGAS]
        self.all_factors = factors
        self.all_table = QTableWidget(len(PLANET_ORDER), len(factors) + 1)
        self.all_table.setHorizontalHeaderLabels([f"D{f}" for f in factors] + ["ВГ"])
        self.all_table.setVerticalHeaderLabels([PLANETS[p][0] for p in PLANET_ORDER])
        self._setup_table(self.all_table, stretch=False)
        self.all_table.verticalHeader().setVisible(True)
        self.all_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.all_table.horizontalHeader().setMinimumSectionSize(36)
        self.all_table.setStyleSheet("QHeaderView::section { padding: 7px 1px; } QTableWidget::item { padding: 0px; }")
        self.all_table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.all_table.horizontalHeaderItem(len(factors)).setToolTip("Варготтама: во скольких варгах тот же знак, что в D1")
        self.all_table.cellDoubleClicked.connect(self._all_cell_clicked)
        v.addWidget(self.all_table, 1)
        return w

    def _build_dasha_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(10, 10, 10, 10)
        self.dasha_now = QLabel("")
        self.dasha_now.setObjectName("bigInfo")
        self.dasha_now.setWordWrap(True)
        v.addWidget(self.dasha_now)
        self.dasha_tree = QTreeWidget()
        self.dasha_tree.setHeaderLabels(["ПЕРИОД (ВИМШОТТАРИ)", "НАЧАЛО", "КОНЕЦ"])
        self.dasha_tree.setAlternatingRowColors(True)
        self.dasha_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.dasha_tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.dasha_tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        v.addWidget(self.dasha_tree, 1)
        hint = QLabel("Уровни: махадаша → антардаша → пратьянтардаша. Текущие периоды выделены красным.")
        hint.setObjectName("hint")
        v.addWidget(hint)
        return w

    def _setup_table(self, t: QTableWidget, stretch: bool = True):
        t.setAlternatingRowColors(True)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.verticalHeader().setVisible(False)
        t.verticalHeader().setDefaultSectionSize(34)
        t.setShowGrid(False)
        if stretch:
            t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def _build_menu(self):
        m = self.menuBar()
        m.setStyleSheet(f"QMenuBar {{ background:{theme.BG2}; border-bottom:1px solid {theme.BORDER}; }}"
                        f"QMenuBar::item:selected {{ background:{theme.BLOOD}; }}"
                        f"QMenu {{ background:{theme.PANEL2}; border:1px solid {theme.BLOOD}; }}"
                        f"QMenu::item {{ padding:6px 24px; }} QMenu::item:selected {{ background:{theme.BLOOD}; }}")
        fm = m.addMenu("Файл")
        a = QAction("Сохранить карту", self, shortcut=QKeySequence("Ctrl+S"), triggered=self._save_current)
        fm.addAction(a)
        fm.addAction(QAction("Сохранить картинку…", self, shortcut=QKeySequence("Ctrl+P"),
                             triggered=self._export_png))
        fm.addSeparator()
        fm.addAction(QAction("Выход", self, shortcut=QKeySequence("Ctrl+Q"), triggered=self.close))
        hm = m.addMenu("Справка")
        hm.addAction(QAction("О программе", self, triggered=self._about))

    # ================= логика =================
    def _set_now(self, keep_place: bool = False):
        now = QDateTime.currentDateTime()
        self.date_edit.setDate(now.date())
        self.time_edit.setTime(now.time())
        if not keep_place:
            self.name_edit.setText("Сейчас")
            res = places.search("Moscow", 1)
            if res:
                self._apply_city(res[0])

    def _search_city(self):
        self._city_results = places.search(self.city_edit.text(), 25)
        self.city_model.setStringList([c.label for c in self._city_results])
        if self._city_results:
            self.city_edit.completer().complete()

    def _city_chosen(self, label: str):
        for c in self._city_results:
            if c.label == label:
                self._apply_city(c)
                return

    def _apply_city(self, c: places.City):
        self._city_tz_std = c.tz_std
        for w in (self.lat_spin, self.lon_spin):
            w.blockSignals(True)
        self.lat_spin.setValue(c.lat)
        self.lon_spin.setValue(c.lon)
        for w in (self.lat_spin, self.lon_spin):
            w.blockSignals(False)
        self.city_edit.setText(c.label)
        self._update_tz()

    def _local_dt(self) -> datetime:
        d, t = self.date_edit.date(), self.time_edit.time()
        return datetime(d.year(), d.month(), d.day(), t.hour(), t.minute(), t.second())

    def _update_tz(self):
        if not self.tz_auto.isChecked():
            self.tz_hint.setText("Пояс задан вручную")
            return
        off, name = places.utc_offset(self.lat_spin.value(), self.lon_spin.value(), self._local_dt(),
                                      getattr(self, "_city_tz_std", self.tz_spin.value()))
        self.tz_spin.setValue(off)
        self.tz_hint.setText(f"{name}, летнее время учтено" if "/" in name else name)

    def birth_data(self) -> BirthData:
        return BirthData(self.name_edit.text().strip() or "Без имени", self._local_dt(),
                         self.city_edit.text().strip(), self.lat_spin.value(), self.lon_spin.value(),
                         self.tz_spin.value(), self.ayan_combo.currentData())

    def calculate(self):
        try:
            self.horo = Horoscope(self.birth_data())
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "Ошибка расчёта", str(e))
            return
        self._refresh_all()
        b = self.horo.birth
        self.statusBar().showMessage(
            f"{b.name} · {b.dt:%d.%m.%Y %H:%M:%S} · UTC{b.tz:+.2f} · {b.lat:.4f}, {b.lon:.4f} · "
            f"аянамша {self.ayan_combo.currentText()} {fmt_deg(self.horo.ayanamsa_value)} · "
            f"расчёт PyJHora {library_version()} + Swiss Ephemeris")

    def _refresh_all(self):
        if not self.horo:
            return
        self.chart_d1.set_data(self.horo.varga(1), varga_title(1))
        self.show_varga(self.current_factor, select=True)
        self._fill_planets()
        self._fill_all_vargas()
        self._fill_dasha()

    def show_varga(self, factor: int, select: bool = True):
        self.current_factor = factor
        if select:
            self.varga_list.blockSignals(True)
            self.varga_list.clearSelection()
            for i in range(self.varga_list.count()):
                if self.varga_list.item(i).data(Qt.ItemDataRole.UserRole) == factor:
                    self.varga_list.setCurrentRow(i)
                    break
            self.varga_list.blockSignals(False)
        self.dn_title.setText(varga_title(factor))
        self.dn_desc.setText(varga_desc(factor))
        if self.horo:
            self.chart_dn.set_data(self.horo.varga(factor), varga_title(factor))
            asc = self.horo.varga(factor)[0]
            self.info_label.setText(f"Лагна D{factor}: {SIGNS[asc.sign]} {fmt_deg(asc.deg)}  ·  "
                                    "точные градусы — при наведении на карту")

    def _varga_selected(self, cur, _prev):
        if cur is not None:
            self.show_varga(cur.data(Qt.ItemDataRole.UserRole), select=False)

    def _style_changed(self):
        for c in (self.chart_d1, self.chart_dn):
            c.set_style(self.style_combo.currentData())

    def _deg_toggled(self, on: bool):
        for c in (self.chart_d1, self.chart_dn):
            c.set_show_degrees(on)

    def _fill_planets(self):
        if not self.horo:
            return
        factor = self.pl_varga.currentData() or 1
        pos = self.horo.varga(factor)
        t = self.pl_table
        t.setRowCount(len(pos))
        for r, p in enumerate(pos):
            nak, pada, nak_lord = self.horo.nakshatra(p.longitude)
            dig = dignity(p.pid, p.sign)
            dig_col = {"Экзальтация": "#8fc07c", "Падение": theme.BLOOD_HI, "Свой знак": "#e8c65a"}.get(dig)
            retro = "R" if p.retro and p.pid not in (7, 8) else ""
            t.setItem(r, 0, item(PLANETS[p.pid][0], theme.PLANET_COLORS.get(p.pid)))
            t.setItem(r, 1, item(SIGNS[p.sign]))
            t.setItem(r, 2, item(fmt_deg(p.deg), center=True))
            t.setItem(r, 3, item(NAKSHATRAS[nak]))
            t.setItem(r, 4, item(str(pada), center=True))
            t.setItem(r, 5, item(PLANETS[nak_lord][0], theme.BONE_DIM))
            t.setItem(r, 6, item(PLANETS[SIGN_LORDS[p.sign]][0], theme.BONE_DIM))
            t.setItem(r, 7, item(dig, dig_col))
            t.setItem(r, 8, item(retro, theme.BLOOD_HI, center=True))
        self.pl_hint.setText("Для варг накшатра считается по градусу планеты внутри варги (как в Jagannatha Hora)."
                             if factor != 1 else "Позиции сидерические, по выбранной аянамше.")

    def _fill_all_vargas(self):
        t = self.all_table
        d1 = {p.pid: p.sign for p in self.horo.varga(1)}
        for c, f in enumerate(self.all_factors):
            for r, p in enumerate(self.horo.varga(f)):
                vg = f != 1 and p.sign == d1[p.pid]
                it = item(SIGNS_SHORT[p.sign], "#ffffff" if vg else theme.BONE, center=True,
                          tip=f"{PLANETS[p.pid][0]} в D{f}: {SIGNS[p.sign]} {fmt_deg(p.deg)}")
                if vg:
                    it.setBackground(QColor(theme.BLOOD_DARK))
                t.setItem(r, c, it)
        for r, pid in enumerate(PLANET_ORDER):
            n = sum(1 for f in self.all_factors[1:] if self.horo.varga(f)[r].sign == d1[pid])
            t.setItem(r, len(self.all_factors), item(str(n), theme.BLOOD_HI, center=True,
                                                     tip="Во скольких варгах тот же знак, что в D1"))

    def _all_cell_clicked(self, _row, col):
        if col < len(self.all_factors):
            self.show_varga(self.all_factors[col])
            self.tabs.setCurrentIndex(0)

    def _fill_dasha(self):
        tree = self.dasha_tree
        tree.clear()
        now = datetime.now()
        current = []
        names = lambda lords: " – ".join(PLANETS[l][0] for l in lords)

        def add(parent, periods, level):
            for per in periods:
                label = names(per.lords) if level == 0 else PLANETS[per.lords[-1]][0]
                node = QTreeWidgetItem([label, f"{per.start:%d.%m.%Y}", f"{per.end:%d.%m.%Y}"])
                is_now = per.start <= now < per.end
                if is_now:
                    current.append(per)
                    for c in range(3):
                        node.setForeground(c, QColor(theme.BLOOD_HI))
                    f = node.font(0); f.setBold(True)
                    for c in range(3):
                        node.setFont(c, f)
                (tree.addTopLevelItem(node) if parent is None else parent.addChild(node))
                if per.children:
                    add(node, per.children, level + 1)
                if is_now:
                    node.setExpanded(True)

        try:
            add(None, self.horo.vimshottari(), 0)
        except Exception as e:  # noqa: BLE001
            self.dasha_now.setText(f"Не удалось рассчитать даши: {e}")
            return
        if current:
            self.dasha_now.setText("Сейчас идёт:  " + names(current[-1].lords))
        else:
            self.dasha_now.setText("Текущая дата вне рассчитанных периодов")

    # ---------- сохранение ----------
    def _load_saved(self) -> list[dict]:
        try:
            return json.loads(self.saved_file.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []

    def _write_saved(self):
        self.saved_file.write_text(json.dumps(self.saved, ensure_ascii=False, indent=2), encoding="utf-8")

    def _refresh_saved(self):
        self.saved_list.clear()
        for d in self.saved:
            dt = datetime.fromisoformat(d["dt"])
            it = QListWidgetItem(f"{d['name']}  ·  {dt:%d.%m.%Y %H:%M}")
            it.setToolTip(d.get("place", ""))
            self.saved_list.addItem(it)

    def _save_current(self):
        b = self.birth_data()
        name, ok = QInputDialog.getText(self, "Сохранить карту", "Название:", text=b.name)
        if not ok or not name.strip():
            return
        b.name = name.strip()
        self.name_edit.setText(b.name)
        d = b.to_dict()
        d["tz_auto"] = self.tz_auto.isChecked()
        self.saved = [s for s in self.saved if s["name"] != b.name] + [d]
        self.saved.sort(key=lambda s: s["name"].lower())
        self._write_saved()
        self._refresh_saved()
        self.statusBar().showMessage(f"Карта «{b.name}» сохранена", 4000)

    def _open_saved(self, it):
        if it is None:
            return
        d = self.saved[self.saved_list.row(it)]
        b = BirthData.from_dict(d)
        self.tz_auto.setChecked(d.get("tz_auto", False))
        self.name_edit.setText(b.name)
        self.date_edit.setDate(QDate(b.dt.year, b.dt.month, b.dt.day))
        self.time_edit.setTime(QTime(b.dt.hour, b.dt.minute, b.dt.second))
        self.city_edit.setText(b.place)
        self.lat_spin.setValue(b.lat)
        self.lon_spin.setValue(b.lon)
        self.tz_spin.setValue(b.tz)
        i = self.ayan_combo.findData(b.ayanamsa)
        self.ayan_combo.blockSignals(True)
        self.ayan_combo.setCurrentIndex(max(i, 0))
        self.ayan_combo.blockSignals(False)
        self.calculate()

    def _delete_saved(self):
        it = self.saved_list.currentItem()
        if it is None:
            return
        d = self.saved[self.saved_list.row(it)]
        if QMessageBox.question(self, "Удалить", f"Удалить карту «{d['name']}»?") == QMessageBox.StandardButton.Yes:
            self.saved.remove(d)
            self._write_saved()
            self._refresh_saved()

    def _export_png(self):
        if not self.horo:
            return
        default = str(data_dir() / f"{self.horo.birth.name}_D1_D{self.current_factor}.png")
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить картинку", default, "PNG (*.png)")
        if path:
            self.tabs.widget(0).grab().save(path, "PNG")
            self.statusBar().showMessage(f"Сохранено: {path}", 5000)

    def _about(self):
        QMessageBox.about(self, "О программе",
                          f"<b>{APP_NAME}</b><br>Бесплатная программа ведической астрологии.<br><br>"
                          f"Расчёты: PyJHora {library_version()} (открытый Python-порт Jagannatha Hora, AGPL-3.0) "
                          "и Swiss Ephemeris (Astrodienst).<br>Варги D1–D150 и любая D-N до D300.<br><br>"
                          "Лицензия программы: AGPL-3.0.")
