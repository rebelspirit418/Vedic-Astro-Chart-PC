# Vedic Astro Chart — ведическая астрология для ПК

Бесплатная программа джйотиш для Windows (работает и на Linux/macOS) в чёрной теме.
Все расчёты взяты из готовых проверенных открытых библиотек, а не «из головы»:

- **[PyJHora](https://github.com/naturalstupid/pyjhora)** — открытый Python-порт Jagannatha Hora
  (по книге П. В. Р. Нарасимха Рао «Vedic Astrology — An Integrated Approach»), лицензия AGPL-3.0;
- **[Swiss Ephemeris](https://github.com/aloistr/swisseph)** (Astrodienst) — эфемериды планет, файлы в папке `ephe/`.

![Карты](docs/screen-charts.png)

## Что умеет

- **Все дробные карты (варги):** D1–D12, D16, D20, D24, D27, D30, D40, D45, D60, **D81, D108, D144, D150**
  и **любая D-N до D300** (поле «Любая D-N»).
- Северный (ромб) и южный (квадрат) стиль карты, ретроградность (R), градусы на карте,
  точные градусы во всплывающей подсказке.
- **Планеты:** знак, градус, накшатра, пада, управители, экзальтация, падение, свой знак — для любой варги.
- **Все варги одной таблицей:** знак каждой планеты во всех 24 варгах, подсветка варготтамы и счётчик.
- **Вимшоттари-даша:** махадаша → антардаша → пратьянтардаша, текущие периоды выделены.
- Аянамши: Лахири, Истинная Читра, Раман, KP, Шри Юктешвар, Истинная Пушья, Фаган-Брэдли.
- **Город по-русски** (офлайн-база ~68 тыс. городов), часовой пояс и **летнее время на дату рождения**
  определяются автоматически (можно задать вручную).
- Сохранение карт (`Документы/VedicAstro/charts.json`) и экспорт картинки PNG.

| Южный стиль, D150 | Все варги | Даши |
|---|---|---|
| ![](docs/screen-south-d150.png) | ![](docs/screen-all-vargas.png) | ![](docs/screen-dasha.png) |

## Установка

### Вариант 1 — готовый .exe (без Python)
Откройте вкладку **Actions** → последний запуск «Сборка Windows .exe» → скачайте `VedicAstroChart-Windows`.
Если создан релиз (тег `v1.0` и т. п.), архив лежит в **Releases**.
Распакуйте и запустите `VedicAstroChart.exe`.

### Вариант 2 — из исходников
Нужен Python 3.10+.

```bat
git clone https://github.com/rebelspirit418/Vedic-Astro-Chart-PC.git
cd Vedic-Astro-Chart-PC
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install --no-deps PyJHora==5.0.6
python run.py
```

PyJHora ставится с `--no-deps`: у неё жёстко закреплены старые версии зависимостей, которые не
собираются на новых Python. Всё, что ей реально нужно, уже есть в `requirements.txt`.

### Собрать .exe самому
```bat
pip install pyinstaller
pyinstaller --noconfirm VedicAstro.spec
```
Результат — `dist\VedicAstroChart\VedicAstroChart.exe`.

## Горячие клавиши
`Ctrl+Enter` — построить, `Ctrl+S` — сохранить карту, `Ctrl+P` — сохранить картинку, `↑/↓` в списке варг — листать карты.

## Структура
```
vedic_astro/engine.py        обёртка над PyJHora: варги, накшатры, даши
vedic_astro/places.py        поиск городов, часовой пояс и летнее время
vedic_astro/vargas.py        названия варг, знаков, планет, накшатр
vedic_astro/ui/              интерфейс (PyQt6): окно, отрисовка карт, тема
ephe/                        файлы Swiss Ephemeris (1800–2400 гг.)
tests/                       проверки расчётов (pytest)
```

## Лицензия
AGPL-3.0, как у PyJHora и Swiss Ephemeris (вариант AGPL). Шрифт Russo One — SIL Open Font License.
