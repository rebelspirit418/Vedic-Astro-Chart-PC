import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vedic_astro import places  # noqa: E402
from vedic_astro.engine import BirthData, Horoscope  # noqa: E402

# Москва, 15.05.1990 10:30 (летнее время, UTC+4), аянамша Лахири
BIRTH = BirthData("test", datetime(1990, 5, 15, 10, 30), "Moscow", 55.7558, 37.6173, 4.0, "LAHIRI")


def h():
    return Horoscope(BIRTH)


def test_ayanamsa_lahiri():
    assert abs(h().ayanamsa_value - 23.7225) < 0.01


def test_rasi_positions():
    pos = {p.pid: p for p in h().varga(1)}
    assert pos[0].sign == 1 and pos[0].deg < 1          # Солнце в начале Тельца
    assert pos[1].sign == 9                              # Луна в Козероге
    assert pos[3].retro and pos[6].retro                 # Меркурий и Сатурн ретроградны
    assert pos["L"].sign == 3                            # Лагна Рак


def test_navamsa_rules():
    d9 = {p.pid: p.sign for p in h().varga(9)}
    assert d9["L"] == 6     # Рак 11°53' -> 4-я навамша от Рака = Весы
    assert d9[0] == 9       # Телец 0°27' -> 1-я навамша от Козерога


def test_all_vargas_up_to_300():
    hh = h()
    for f in list(range(1, 301)):
        pos = hh.varga(f)
        assert len(pos) == 10
        assert all(0 <= p.sign < 12 and 0 <= p.deg < 30 for p in pos)


def test_vimshottari_120_years():
    tree = h().vimshottari()
    assert len(tree) == 9
    total = (tree[-1].end - tree[0].start).days / 365.2425
    assert abs(total - 120) < 0.5
    assert all(len(md.children) == 9 for md in tree)


def test_city_search_russian():
    assert places.search("москва", 1)[0].country == "Russia"
    off, name = places.utc_offset(55.75, 37.61, datetime(1990, 5, 15, 10, 30), 3.0)
    assert name == "Europe/Moscow" and off == 4.0
