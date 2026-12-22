# План разработки: переносимый `poe2-toolkit`

**Ветка:** `feat/portable-skillpack` от `main`  
**Цель:** получить отдельную папку `poe2-toolkit/`, которую можно скопировать в другой проект/на другую машину, настроить через `.env` и использовать с тремя скиллами без привязки к `F:/JAVA/POE2` и личным данным.

---

## 1. Состав результата

Создать в корне репозитория:

```text
poe2-toolkit/
├─ README.md
├─ .env.example
├─ .gitignore
├─ skills/
│  ├─ poe2-character-audit/SKILL.md
│  ├─ poe2-gear-upgrade/SKILL.md
│  └─ poe2-stash-eval/SKILL.md
├─ scripts/
│  ├─ poe2_config.py
│  ├─ poe2_doctor.py
│  ├─ ninja_sync.py
│  ├─ gear_upgrade.py
│  ├─ stash_price_eval.py
│  ├─ trade_find.py
│  ├─ sniper_lib.py
│  ├─ sniper_stages.py
│  └─ sniper_ref.py
└─ examples/
   ├─ item_example.txt
   └─ items_template.py
```

В `poe2-toolkit/` **не входят**:
- `.env`, `.cache/`, `.zcode/config.json`;
- `reports/`, личные отчёты и JSON;
- `scripts/archive/char10_stash/`;
- снапшоты `ninja_char9/10`, `items_stash_eval_char10.*`, `stash_reprice_char10.json`;
- клон `poe2brain/` и его runtime.

Канонические исходники остаются в `.zcode/skills/` и `scripts/`. Для сборки/проверки добавить в основной репозиторий `scripts/export_toolkit.py` (по allowlist копирует активные файлы в `poe2-toolkit/` и умеет `--check`), чтобы копии не разъезжались.

---

## 2. Единый `.env` и `poe2_config.py`

### Приоритет настроек
`CLI-аргумент` → `переменная окружения` → `.env` → дефолт.

### `.env.example`

| Переменная | Назначение | Дефолт |
|---|---|---|
| `POE2_ROOT` | корень проекта/данных | корень toolkit |
| `POE2BRAIN_HOME` | путь к клону `poe2brain` | `./poe2brain`, иначе установленный пакет |
| `POE2BRAIN_CACHE_DIR` | кэш poe2brain/PoB2 | `<root>/.cache` |
| `POE2_REPORTS_DIR` | отчёты | `<root>/reports` |
| `POE2_ITEMS_DIR` | входные предметы | `<root>/items` |
| `POE2_BUILDS_DIR` | экспорт билдов | `<root>/builds` |
| `POE2_DOCS_DIR` | входные дампы/документы | `<root>/docs` |
| `POE2_LEAGUE` | лига для Trade2/PoB2 | из `poe2brain` |
| `POE2_SLOT` | PoB2-слот по умолчанию | пусто |
| `POE2_MAIN_SKILL` | основной скилл по умолчанию | пусто |
| `POE2_REQUEST_DELAY` | пауза между запросами Trade2 | `0.3` |
| `POE_NINJA_ACCOUNT` | аккаунт poe.ninja | пусто |
| `POE_NINJA_LEAGUE` | лига-слаг poe.ninja | из `POE2_LEAGUE` |
| `POE_NINJA_CHARACTER` | имя персонажа | пусто |
| `POE_NINJA_COOKIE` | только для `--refresh`, секрет | пусто |

`POE2_ENV_FILE` — отдельная переменная окружения, чтобы указать путь к `.env` вне корня.

### `poe2_config.py`
- парсит `.env` без сторонних зависимостей: комментарии, `export`, кавычки, UTF-8 BOM;
- загружает `.env` при импорте до импорта `poe2brain`, чтобы `POE2BRAIN_CACHE_DIR` уже был установлен;
- вычисляет корень от `__file__` или `POE2_ROOT`;
- разрешает относительные пути от корня;
- находит `poe2brain` через `POE2BRAIN_HOME`, соседний `./poe2brain/src` или установленный пакет;
- функции для `reports/items/builds/cache/db`, лиги, слота, задержки;
- **никогда не печатает значения секретов**.

---

## 3. Правки скриптов

| Скрипт | Что заменить |
|---|---|
| `sniper_lib.py` | `ROOT`, `DB`, `ITEMS_DIR`, `REPORTS`, `BUILDS`, `GEMS_LUA`, `SKILLS_DIR`; `sys.path`; `POE2BRAIN_CACHE_DIR` |
| `ninja_sync.py` | `ROOT`, `REPORTS`, путь к `.env`, `sys.path`; убрать личные примеры аккаунта; лига/слот/скилл из env/CLI |
| `gear_upgrade.py` | `ROOT`, `REPORTS`, `LEAGUE_DEFAULT`, `sys.path`, кэш; лига из env; `--main-skill` из `POE2_MAIN_SKILL` или снапшота |
| `trade_find.py` | `LEAGUE_DEFAULT`, `sys.path`; `--league` из env; `--slot` может брать `POE2_SLOT` |
| `stash_price_eval.py` | `ROOT`, `REPORTS`, `sys.path`, `LEAGUE_DEFAULT`; `--slot` из `POE2_SLOT`; дефолтная задержка из `POE2_REQUEST_DELAY`; примеры без `char10` |
| `sniper_stages.py`, `sniper_ref.py` | `sys.path` и импорты через конфиг; проверить остальные абсолютные пути |
| `items_dump_ru.py` | Оставить в основном репозитории; в первый релиз toolkit не включать |

Дополнительно:
- если `POE2_MAIN_SKILL` не задан и не передан CLI — использовать `main_skill` из последнего `ninja_sync.json`, иначе понятная ошибка;
- если лига не задана — брать из `.env`/`poe2brain`, не хардкодить `Conquerors of Wraeclast`;
- после правок `grep` по toolkit не должен находить `F:/`, `JAVA`, `char10`, `MEGAPIXAR`, `soft_pickles`.

---

## 4. Скиллы

Обновить все три `SKILL.md`:

- команды запуска без абсолютных путей — от корня проекта/toolkit;
- описать `.env` как основной источник путей, лиги, слота, персонажа;
- первый шаг — проверка окружения `poe2_doctor.py`;
- убрать ссылки на `char10_stash` и личные примеры;
- для `poe2-stash-eval`: ссылаться на `examples/items_template.py`, сохранить описание взвешенной медианы, `confidence_pct`, лимита `ilvl ±10` и fallback-логики;
- для `poe2-gear-upgrade` и `poe2-character-audit`: описать общий синк персонажа, лигу и выбор слота через `.env`/CLI;
- правила безопасности: не печатать `.env`/cookie, не коммитить секреты.

---

## 5. `poe2_doctor.py`

Проверяет:

- Python версии и наличие `uv`;
- импорт `poe2brain`;
- `POE2BRAIN_CACHE_DIR` и наличие PoB2 runtime;
- наличие и валидность `.env`;
- какие ключи заданы — только `set / missing`, **без значений** `POE_NINJA_COOKIE` и других секретов;
- доступные каталоги `reports/`, `items/`, `builds/`;
- опционально `--network`: доступность Trade2 без авторизации;
- опционально `--slot`: существование PoB2-слота.

Вывод — читаемый отчёт; добавить `--json` для автоматизации. Код возврата ненулевой при критических проблемах.

---

## 6. README и примеры

README должен содержать:

- что это за набор и какие 3 скилла внутри;
- требования: Python, `uv`, `poe2brain`, PoB2 runtime, `curl` для poe.ninja;
- быстрый старт: скопировать `poe2-toolkit`, скопировать `skills/*` в каталог скиллов агента (`.zcode/skills`, `.claude/skills` или аналог), создать `.env`, запустить `poe2_doctor.py`;
- таблицу переменных `.env`;
- примеры запуска всех трёх скиллов;
- где лежат результаты (`reports/`, `items/`, `builds/`);
- ограничения Trade2 rate limit и как ставить `POE2_REQUEST_DELAY`;
- безопасность и `.gitignore`;
- troubleshooting: нет `poe2brain`, нет PoB2 runtime, персонаж не найден, пустой `.env`, нет прав на запись.

Примеры:
- `examples/item_example.txt` — валидный английский PoE2 Ctrl+C предмет;
- `examples/items_template.py` — шаблон `ITEMS = [{"text": "..."}]`;
- оба проверить парсером `poe2brain`.

---

## 7. Git и этапы работ

1. Ветка `feat/portable-skillpack`.
2. Добавить `poe2_config.py`, `.env.example`, обновить `.gitignore`.
3. Перевести на конфиг `sniper_lib.py`, `ninja_sync.py`, `gear_upgrade.py`, `trade_find.py`, `stash_price_eval.py`, `sniper_stages.py`, `sniper_ref.py`.
4. Обновить `.zcode/skills/*` под переносимые пути и `.env`.
5. Добавить `poe2_doctor.py`, README и `examples/`.
6. Собрать `poe2-toolkit/` через `export_toolkit.py`; проверить `--check`.
7. Провести тесты ниже.
8. Закоммитить в ветку; в `main` не мержить до твоего подтверждения.

---

## 8. Критерии приёмки

- [ ] `poe2-toolkit/` можно скопировать в отдельный путь с пробелами/другим диском и запустить без `F:/JAVA/POE2`.
- [ ] Без `.env` `poe2_doctor.py` понятно сообщает, чего не хватает.
- [ ] С `.env` настройки путей, лиги, слота, персонажа и кэша подхватываются всеми скриптами.
- [ ] `CLI` перекрывает `env`, `env` перекрывает `.env`.
- [ ] `python -I` синтаксис/импорт всех скриптов проходит.
- [ ] `--help` работает у всех скриптов.
- [ ] `stash_price_eval.py` на `examples/item_example.txt --no-pob` отрабатывает и пишет отчёт с `confidence_pct`.
- [ ] `poe2_doctor.py` не печатает значения cookie/секретов даже при наличии тестового cookie в `.env`.
- [ ] В `poe2-toolkit/` нет личных отчётов, архива char10, `.cache`, `.env`, снапшотов персонажа.
- [ ] `grep` по toolkit чист от абсолютных путей и личных имён.
- [ ] README позволяет новому пользователю пройти путь от установки до первого запуска без чтения исходников.
