# poe2-toolkit

Переносимый набор из трёх скиллов и скриптов для Path of Exile 2: синхронизация
персонажа с poe.ninja, аудит билда в headless PoB2, подбор апгрейдов на живом Trade2 и
оценка предметов из сундука. Ничего личного внутри нет: пути, лига, слот и профиль
poe.ninja задаются через `.env`.

Скиллы:

| Скилл | Что делает |
|---|---|
| `skills/poe2-character-audit` | Тянет публичный PoB-экспорт персонажа с poe.ninja, сохраняет снапшот, считает PoB2 и делает аудит |
| `skills/poe2-gear-upgrade` | Ищет апгрейды на Trade2 под бюджет/слот/цель, перемеряет шортлист в PoB2 и выдаёт ссылки |
| `skills/poe2-stash-eval` | Оценивает предметы по живым аналогам Trade2 (взвешенная медиана + `confidence_pct`) и проверяет их в билде |

Скрипты (`scripts/`): `ninja_sync.py`, `gear_upgrade.py`, `stash_price_eval.py`,
`trade_find.py`, `poe2_doctor.py`, `poe2_config.py`, а также общие модули PoB2
(`sniper_lib.py`, `sniper_stages.py`, `sniper_ref.py`).

---

## Требования

- Python **3.12+** и [`uv`](https://docs.astral.sh/uv/getting-started/installation/).
- `poe2brain` — клон/установленный пакет (по умолчанию ожидается папка `./poe2brain` рядом
  со скриптами; другой путь — через `POE2BRAIN_HOME` в `.env`).
- Headless PoB2 runtime в `POE2BRAIN_CACHE_DIR` (по умолчанию `<root>/.cache`).
- `curl` в `PATH` — для poe.ninja запросов в `ninja_sync.py`.
- Доступ к `poe.ninja` и `pathofexile.com/api/trade2` (торговля идёт без авторизации).

---

## Быстрый старт

1. Скопируй папку `poe2-toolkit/` в удобное место (можно с пробелами и на другой диск) и
   открой в ней терминал:

   ```bash
   cd /path/to/poe2-toolkit
   ```

2. Установи/подключи `poe2brain`:

   ```bash
   # вариант 1: клон рядом со скриптами (путь по умолчанию)
   git clone https://github.com/lifan-builds/poe2brain.git poe2brain
   uv sync --project poe2brain

   # вариант 2: poe2brain уже установлен в активном окружении
   # тогда скрипты можно запускать через python -I scripts/<script>.py
   # либо укажи путь к клону в POE2BRAIN_HOME в .env
   ```

3. Создай `.env` из шаблона и заполни профиль poe.ninja (`.env` не коммитится):

   ```bash
   cp .env.example .env
   ```

   Минимум для синхронизации персонажа:

   ```dotenv
   POE_NINJA_ACCOUNT=твой-аккаунт-0000
   POE_NINJA_CHARACTER=имя_персонажа
   # POE_NINJA_LEAGUE=conquerorsofwraeclast  # необязательно, выводится из POE2_LEAGUE
   # POE2_LEAGUE=Conquerors of Wraeclast
   # POE2_SLOT=ninja_char1
   # POE2_MAIN_SKILL=Lightning Arrow
   ```

4. Собери PoB2 runtime **в кэш toolkit** (это важно — иначе doctor его не найдёт):

   ```bash
   POE2BRAIN_CACHE_DIR="$PWD/.cache" uv run --project poe2brain poe2 bootstrap pob2
   ```

   (В PowerShell: `$env:POE2BRAIN_CACHE_DIR="$PWD\.cache"; uv run --project poe2brain poe2 bootstrap pob2`.)

5. Скопируй скиллы в каталог скиллов твоего агента, например `.zcode/skills/`,
   `.claude/skills/` или аналог:

   ```bash
   cp -r skills/* /path/to/agent/skills/
   ```

6. Проверь окружение:

   ```bash
   uv run --project poe2brain python -I scripts/poe2_doctor.py
   ```

   Все критичные пункты должны быть `[OK]` (или понятные `[WARN]`, которые не мешают
   нужному сценарию). `--json` даёт машиночитаемый вывод, `--network` дополнительно
   проверяет Trade2, `--slot <slot>` — наличие сохранённого PoB2-слота.

---

## Настройки `.env`

Приоритет: **CLI-аргумент → переменная окружения → `.env` → значение по умолчанию**.
Относительные пути считаются от `POE2_ROOT`. Секреты (`POE_NINJA_COOKIE`, `POESESSID`)
никогда не выводятся `poe2_doctor.py` — только `set`/`missing`.

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `POE2_ROOT` | корень данных/проекта | родитель папки `scripts/` |
| `POE2BRAIN_HOME` | путь к клону `poe2brain` | `<root>/poe2brain`, иначе установленный пакет |
| `POE2BRAIN_CACHE_DIR` | кэш PoE2/PoB2 | `<root>/.cache` |
| `POE2_REPORTS_DIR` | отчёты | `<root>/reports` |
| `POE2_ITEMS_DIR` | входные/сохранённые предметы | `<root>/items` |
| `POE2_BUILDS_DIR` | экспорт билдов | `<root>/builds` |
| `POE2_DOCS_DIR` | документы/дампы | `<root>/docs` |
| `POE2_LEAGUE` | лига Trade2/PoB2 | из `poe2brain` |
| `POE2_SLOT` | PoB2-слот по умолчанию | пусто |
| `POE2_MAIN_SKILL` | основной скилл по умолчанию | пусто (берётся из последнего `ninja_sync.json`) |
| `POE2_REQUEST_DELAY` | пауза между запросами Trade2, сек | `0.3` |
| `POE_NINJA_ACCOUNT` | аккаунт poe.ninja | пусто |
| `POE_NINJA_LEAGUE` | лига-слаг poe.ninja | слаг из `POE2_LEAGUE` |
| `POE_NINJA_CHARACTER` | имя персонажа | пусто |
| `POE_NINJA_COOKIE` | cookie для `--refresh`, секрет | пусто |

`POE2_ENV_FILE` — переменная окружения (не из `.env`), позволяющая указать `.env`
в другом месте. Секреты в репозиторий не попадают: `.env` и `.cache/` в `.gitignore`.

---

## Примеры запуска

Все команды — из корня toolkit. Если `poe2brain` установлен не в `./poe2brain`,
замени `--project poe2brain` на путь к своему окружению/клону или запускай
`python -I scripts/<script>.py` из активированного окружения.

### 1. Синхронизация персонажа и аудит

```bash
uv run --project poe2brain python -I scripts/ninja_sync.py
# если в .env есть POE_NINJA_COOKIE и нужно обновить модель на стороне poe.ninja:
uv run --project poe2brain python -I scripts/ninja_sync.py --refresh
```

Результат: `reports/ninja_sync.log`, `reports/ninja_sync.json`,
`reports/ninja_model_latest.json`, `reports/ninja_charN.xml` и `ninja_charN_code.txt`.
Основной скилл берётся из `--main-skill`, затем `POE2_MAIN_SKILL`, затем из прошлого
`ninja_sync.json`; если не задан нигде — скрипт попросит его указать.

### 2. Подбор апгрейда на Trade2

```bash
uv run --project poe2brain python -I scripts/gear_upgrade.py \
  --budget "6alch,7regal" --equip "Belt" --objective res \
  --stat "res>=30" --save belt_upgrade
```

Бюджет можно задавать по валютам (`--ex`, `--regal`, `--alch` или строкой `--budget`).
Без `--equip` скрипт сам выберет набор слотов под `--objective`. Результат:
`reports/<save>.json` и `reports/<save>.md` со ссылками на лоты.

### 3. Оценка предметов из сундука

```bash
# английский Ctrl+C-дамп (несколько предметов через пустую строку)
uv run --project poe2brain python -I scripts/stash_price_eval.py \
  --file items/dump_en.txt --save stash_eval

# один пример без PoB2-расчёта
uv run --project poe2brain python -I scripts/stash_price_eval.py \
  --file examples/item_example.txt --no-pob --save example_eval

# список ITEMS из Python-файла (шаблон — examples/items_template.py)
uv run --project poe2brain python -I scripts/stash_price_eval.py \
  --items-py examples/items_template.py --no-pob --save template_eval
```

Русский дамп парсер не читает: переведи предметы в английский формат (образец —
`examples/item_example.txt`) и сохрани в `items/<name>_items.py`. В отчёте для каждого
предмета будут цены в **алхимии / exalt / chaos**, ступень поиска, число аналогов и
`confidence_pct` (0–100). Если задан `--slot` или `POE2_SLOT`, добавятся PoB2-дельты
DPS/EHP и проверка `attributes_met`.

### 4. Прямой поиск по Trade2

```bash
uv run --project poe2brain python -I scripts/trade_find.py \
  --category ring --base "Iron Ring" --budget 5 --max-level 20 \
  --list-only --save ring_search
```

---

## Где лежат результаты

- `reports/` (`POE2_REPORTS_DIR`) — JSON/MD отчёты, логи, `ninja_sync.json`, снапшоты
  `ninja_charN.xml`, `ninja_model_latest.json`.
- `items/` (`POE2_ITEMS_DIR`) — сохраняемые тексты предметов.
- `builds/` (`POE2_BUILDS_DIR`) — экспортированные `<name>.xml` + `<name>_code.txt`.
- `.cache/` (`POE2BRAIN_CACHE_DIR`) — PoB2 runtime, `pob_slots/<slot>.xml`, кэш HTTP.

---

## Ограничения Trade2 и rate limit

- Trade2 публичный и неавторизованный: лимиты GGG общие на IP, при большом числе
  запросов возможны паузы или HTTP 429.
- В `stash_price_eval.py` пауза между поисками — `POE2_REQUEST_DELAY` (по умолчанию
  0.3 с; можно задать `--delay`). Если ловишь задержки/429, увеличь до `1.5–5` секунд.
- Длинный список предметов удобно оценивать частями (`--start`, `--limit`) — отчёт
  сохраняется после каждого предмета.
- Лоты на Trade2 живые: цена в отчёте — медиана выставленных лотов, а не гарантия
  сделки; ссылка может перестать находить лот после продажи.

---

## Безопасность

- `.env` и `.cache/` не коммитятся; в git попадает только `.env.example` без значений.
- **Никогда не печатай и не логируй `POE_NINJA_COOKIE`/`POESESSID` и не читай `.env`
  целиком в ответ.** `poe2_doctor.py` показывает только `set`/`missing`.
- `poe2brain/` — внешний клон: не редактируй его. Обновление — через `uv`/`poe2 update`.
- Запускай скрипты с `python -I`, чтобы Python не подхватывал чужие модули из текущей
  папки. Запуск `python -I scripts/<script>.py` работает и без `uv`, если зависимости
  `poe2brain` уже стоят в активном окружении.

---

## Разработка и синхронизация копий

В основном репозитории канонические исходники лежат в `scripts/` и `.zcode/skills/`;
папка `poe2-toolkit/` собирается/проверяется скриптом `scripts/export_toolkit.py`
(`--check` проверяет расхождение копий). Не правь копии в `poe2-toolkit/scripts/`
и `poe2-toolkit/skills/` вручную — меняй исходники и пересобирай toolkit.

---

## Устранение неполадок

| Проблема | Что сделать |
|---|---|
| `poe2brain` не импортируется / `ModuleNotFoundError` | Склонируй `poe2brain` рядом или укажи `POE2BRAIN_HOME` в `.env`; выполни `uv sync --project poe2brain`; проверь `--project` в команде |
| `poe2_doctor.py` пишет `[FAIL] pob2_runtime` | Собери runtime в нужный кэш: `POE2BRAIN_CACHE_DIR="$PWD/.cache" uv run --project poe2brain poe2 bootstrap pob2`. Убедись, что `POE2BRAIN_CACHE_DIR` в `.env` и в shell совпадают |
| `poe2_doctor.py` пишет `[FAIL] gamedata_db` | Проверь `POE2BRAIN_HOME`/установку `poe2brain`; в клоне должен быть `data/poe2.sqlite` |
| Персонаж не найден (`character model not found` / HTTP 4xx) | Проверь `POE_NINJA_ACCOUNT`, `POE_NINJA_CHARACTER`, `POE_NINJA_LEAGUE`; профиль должен быть публичным и проиндексированным poe.ninja; можно передать `--url` |
| Модель poe.ninja старая | Нажми «Refresh character» в профиле на сайте или задай `POE_NINJA_COOKIE` в `.env` и запусти `ninja_sync.py --refresh`; без cookie `--refresh` не сработает |
| `main skill is not set` | Передай `--main-skill`/`--skill` или задай `POE2_MAIN_SKILL` в `.env` (или один раз запусти синк с явным скиллом) |
| Пустой `.env` / doctor показывает `missing` | Скопируй `.env.example` в `.env` и заполни нужные ключи; проверь, что запускаешь из корня toolkit или задан `POE2_ENV_FILE` |
| Нет прав на запись | Проверь права на `reports/`, `items/`, `builds/`, `.cache/` или переопредели их пути в `.env`; doctor покажет `not writable` |
| `curl not found in PATH` | Установи `curl` (нужен для poe.ninja) или добавь его в `PATH` |
| Python слишком старый | Нужен Python 3.12+; используй `uv` с подходящей версией |
