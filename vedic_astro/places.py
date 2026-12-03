"""Офлайн-поиск городов (база GeoNames из PyJHora, ~68 тыс. городов)
и определение часового пояса с учётом летнего времени на дату рождения."""
from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya", "і": "i", "ї": "yi", "є": "ye", "ґ": "g",
}
# Популярные города, где транслитерация не совпадает с английским названием
_ALIASES = {
    "москва": "moscow", "санкт-петербург": "saint petersburg", "петербург": "saint petersburg",
    "питер": "saint petersburg", "киев": "kyiv", "киів": "kyiv", "київ": "kyiv",
    "харьков": "kharkiv", "одесса": "odesa", "львов": "lviv", "днепр": "dnipro",
    "минск": "minsk", "алматы": "almaty", "алма-ата": "almaty", "ташкент": "tashkent",
    "тбилиси": "tbilisi", "ереван": "yerevan", "баку": "baku", "кишинев": "chisinau",
    "кишинёв": "chisinau", "рига": "riga", "вильнюс": "vilnius", "таллин": "tallinn",
    "варшава": "warsaw", "прага": "prague", "вена": "vienna", "берлин": "berlin",
    "париж": "paris", "лондон": "london", "рим": "rome", "мадрид": "madrid",
    "нью-йорк": "new york", "токио": "tokyo", "пекин": "beijing", "дели": "delhi",
    "нью-дели": "new delhi", "мумбаи": "mumbai", "бангкок": "bangkok", "дубай": "dubai",
    "стамбул": "istanbul", "анкара": "ankara", "тель-авив": "tel aviv", "иерусалим": "jerusalem",
    "бишкек": "bishkek", "астана": "astana", "душанбе": "dushanbe", "ашхабад": "ashgabat",
    "нижний новгород": "nizhniy novgorod", "ростов-на-дону": "rostov-na-donu",
    "екатеринбург": "yekaterinburg", "уфа": "ufa", "самара": "samara",
}


def translit(text: str) -> str:
    t = text.strip().lower()
    if t in _ALIASES:
        return _ALIASES[t]
    return "".join(_CYR.get(ch, ch) for ch in t)


@dataclass
class City:
    name: str
    region: str
    country: str
    lat: float
    lon: float
    tz_std: float
    keys: tuple

    @property
    def label(self) -> str:
        parts = [self.name] + [p for p in (self.region, self.country) if p and p != self.name]
        return ", ".join(parts)


def _db_path() -> str:
    import jhora
    return os.path.join(os.path.dirname(jhora.__file__), "data", "geonames_places_5k.csv")


@lru_cache(maxsize=1)
def load_cities() -> list[City]:
    cities = []
    with open(_db_path(), encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                alt = [a.lower() for a in row["alternate_names"].split("|") if a]
                keys = tuple(dict.fromkeys([row["place_name"].lower()] + alt))
                cities.append(City(row["place_name"], row["state"], row["country"],
                                   float(row["latitude"]), float(row["longitude"]),
                                   float(row["timezone_hours"]), keys))
            except (ValueError, KeyError):
                continue
    return cities


def search(query: str, limit: int = 30) -> list[City]:
    q = query.strip().lower()
    if len(q) < 2:
        return []
    variants = {q, translit(q)}
    exact, prefix, contains = [], [], []
    for c in load_cities():
        best = None
        for k in c.keys:
            for v in variants:
                if k == v:
                    best = 0
                    break
                if k.startswith(v):
                    best = 1 if best is None else min(best, 1)
                elif best is None and len(v) >= 4 and v in k:
                    best = 2
            if best == 0:
                break
        if best is not None:
            (exact, prefix, contains)[best].append(c)
    # крупные/известные (с коротким именем) — выше
    key = lambda c: (c.country not in ("Russia", "Ukraine", "Belarus", "Kazakhstan"), len(c.name))
    return (sorted(exact, key=key) + sorted(prefix, key=key) + sorted(contains, key=key))[:limit]


def timezone_name(lat: float, lon: float) -> str | None:
    try:
        from timezonefinder import TimezoneFinder
    except ImportError:
        return None
    tf = _tf()
    return tf.timezone_at(lat=lat, lng=lon) if tf else None


@lru_cache(maxsize=1)
def _tf():
    try:
        from timezonefinder import TimezoneFinder
        return TimezoneFinder()
    except Exception:
        return None


def utc_offset(lat: float, lon: float, local_dt: datetime, fallback: float) -> tuple[float, str]:
    """Смещение от UTC (часы) для местного времени рождения, учитывая летнее время
    и исторические изменения поясов. Возвращает (смещение, название пояса)."""
    name = timezone_name(lat, lon)
    if not name:
        return fallback, "по базе городов (без летнего времени)"
    try:
        from zoneinfo import ZoneInfo
        off = local_dt.replace(tzinfo=ZoneInfo(name)).utcoffset()
        return off.total_seconds() / 3600.0, name
    except Exception:
        return fallback, "по базе городов (без летнего времени)"
