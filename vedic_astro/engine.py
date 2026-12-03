"""Расчётное ядро. Все астрономические и джйотиш-расчёты делает библиотека
PyJHora (https://github.com/naturalstupid/pyjhora, AGPL-3.0) поверх
Swiss Ephemeris. Здесь только удобная обёртка под интерфейс."""
from __future__ import annotations

import contextlib
import io
import os
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from .vargas import NAKSHATRA_LORDS, PLANET_ORDER


def resource_path(*parts: str) -> str:
    """Путь к файлам программы (работает и в .exe от PyInstaller)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)


EPHE_DIR = resource_path("ephe")

# PyJHora при импорте печатает служебные строки — глушим их.
with contextlib.redirect_stdout(io.StringIO()):
    import swisseph as swe
    from jhora import const, utils
    from jhora.panchanga import drik
    from jhora.horoscope.chart import charts
    from jhora.horoscope.dhasa.graha import vimsottari

# PyJHora ставит свой путь к эфемеридам — подменяем на наши файлы (.se1).
swe.set_ephe_path(EPHE_DIR)


def set_ayanamsa(mode: str) -> None:
    const._DEFAULT_AYANAMSA_MODE = mode
    drik.set_ayanamsa_mode(mode)


@dataclass
class BirthData:
    name: str
    dt: datetime            # местные дата и время рождения
    place: str
    lat: float
    lon: float
    tz: float               # смещение от UTC в часах на момент рождения (с учётом летнего времени)
    ayanamsa: str = "LAHIRI"

    def to_dict(self) -> dict:
        return {"name": self.name, "dt": self.dt.isoformat(), "place": self.place,
                "lat": self.lat, "lon": self.lon, "tz": self.tz, "ayanamsa": self.ayanamsa}

    @classmethod
    def from_dict(cls, d: dict) -> "BirthData":
        return cls(d["name"], datetime.fromisoformat(d["dt"]), d.get("place", ""),
                   float(d["lat"]), float(d["lon"]), float(d["tz"]), d.get("ayanamsa", "LAHIRI"))


@dataclass
class PlanetPos:
    pid: object             # 'L' или 0..8
    sign: int               # 0..11
    deg: float              # градусы внутри знака
    retro: bool = False

    @property
    def longitude(self) -> float:
        return self.sign * 30 + self.deg


@dataclass
class DashaPeriod:
    lords: tuple
    start: datetime
    end: datetime
    children: list = field(default_factory=list)


def jd_to_local_dt(jd: float) -> datetime:
    y, m, d, h = utils.jd_to_gregorian(jd)
    return datetime(y, m, d) + timedelta(hours=h)


class Horoscope:
    def __init__(self, birth: BirthData):
        self.birth = birth
        set_ayanamsa(birth.ayanamsa)
        dt = birth.dt
        self.place = drik.Place(birth.place or "Место", birth.lat, birth.lon, birth.tz)
        self.jd = utils.julian_day_number(drik.Date(dt.year, dt.month, dt.day),
                                          (dt.hour, dt.minute, dt.second))
        self.ayanamsa_value = drik.get_ayanamsa_value(self.jd - birth.tz / 24.0)
        self._rasi = charts.rasi_chart(self.jd, self.place)
        self.retro = set(drik.planets_in_retrograde(self.jd, self.place))
        self._cache: dict[int, list[PlanetPos]] = {}

    # ---- варги ----
    def varga(self, factor: int) -> list[PlanetPos]:
        if factor not in self._cache:
            raw = (self._rasi if factor == 1 else
                   charts.divisional_positions_from_rasi_positions(self._rasi, divisional_chart_factor=factor))
            by_id = {p: (s, d) for p, (s, d) in raw}
            res = []
            for pid in PLANET_ORDER:
                if pid in by_id:
                    s, d = by_id[pid]
                    res.append(PlanetPos(pid, int(s), float(d), pid in self.retro))
            self._cache[factor] = res
        return self._cache[factor]

    # ---- накшатры (по D1) ----
    @staticmethod
    def nakshatra(longitude: float) -> tuple[int, int, int]:
        """Возвращает (индекс накшатры 0..26, пада 1..4, управитель)."""
        nak, pada, _ = drik.nakshatra_pada(longitude % 360)
        return nak - 1, pada, NAKSHATRA_LORDS[(nak - 1) % 9]

    # ---- Вимшоттари даша ----
    def vimshottari(self) -> list[DashaPeriod]:
        dt = self.birth.dt
        _, rows = vimsottari.get_dhasa_antardhasa(
            drik.Date(dt.year, dt.month, dt.day), (dt.hour, dt.minute, dt.second), self.place,
            dhasa_level_index=3, return_exact_bounds=True)
        tree: list[DashaPeriod] = []
        for lords, start, end, _dur in rows:
            lords = tuple(lords)
            s, e = jd_to_local_dt(start), jd_to_local_dt(end)
            nodes = tree
            for depth in range(len(lords)):
                key = lords[:depth + 1]
                if not nodes or nodes[-1].lords != key:
                    nodes.append(DashaPeriod(key, s, e))
                node = nodes[-1]
                node.end = e
                nodes = node.children
        return tree


@lru_cache(maxsize=1)
def library_version() -> str:
    try:
        from importlib.metadata import version
        return version("PyJHora")
    except Exception:
        return "?"
