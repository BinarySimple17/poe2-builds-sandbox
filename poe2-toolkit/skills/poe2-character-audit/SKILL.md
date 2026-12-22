---
name: poe2-character-audit
description: Синхронизировать персонажа Path of Exile 2 с poe.ninja через scripts/ninja_sync.py, пересчитать билд в headless PoB2 и провести аудит. Использовать, когда просят обновить/подтянуть персонажа, синхронизировать профиль poe.ninja, проверить текущий билд или сравнить его с прошлым снапшотом.
---

# PoE2: обновить персонажа с poe.ninja и провести аудит

## Параметры и секреты

- Все команды выполняются из корня toolkit/репозитория (папка, где лежат `scripts/` и
  `.env`). Пути, лига, PoB2-слот и основной скилл читаются из `.env` через `poe2_config.py`.
- `POE_NINJA_ACCOUNT`, `POE_NINJA_LEAGUE`, `POE_NINJA_CHARACTER`, `POE2_LEAGUE`,
  `POE2_SLOT`, `POE2_MAIN_SKILL`, `POE2_REQUEST_DELAY`, `POE2BRAIN_HOME`,
  `POE2BRAIN_CACHE_DIR`, `POE2_REPORTS_DIR` — в `.env` (шаблон `.env.example`).
  `POE2_ENV_FILE` может указать на `.env` вне корня. Сам `.env` в `.gitignore`.
- Если `.env` отсутствует — скопируй `.env.example` в `.env` и впиши аккаунт/лигу/персонажа
  (или передай их разово через `--account`, `--league`, `--character`, `--url`).
- `POE_NINJA_COOKIE` (если есть) лежит только в `.env` или окружении. **Никогда не печатай
  его, не читай `.env` целиком в ответ, не копируй в `reports/`, логи, коммиты или ответ
  пользователю.** Проверять наличие можно так (выводит только `cookie-present`/`no-cookie`):

  ```bash
  python -I -c "import sys; sys.path.insert(0, 'scripts'); import poe2_config as C; print('cookie-present' if C.ninja_cookie() else 'no-cookie')"
  ```

## Шаг 0. Проверить окружение

```bash
uv run --project poe2brain python -I scripts/poe2_doctor.py
# если клон poe2brain лежит в другом месте (POE2BRAIN_HOME), укажи его через --project
```

Если doctor нашёл `[FAIL]` (нет `poe2brain`, gamedata/PoB2 runtime и т.п.) — сначала
исправь окружение по его подсказкам и только потом продолжай.

## Запуск

1. Если cookie есть и пользователь просит именно обновить модель poe.ninja — добавь
   `--refresh`. Если cookie нет — запускай без `--refresh` (скрипт возьмёт текущую модель
   poe.ninja и предупредит, если она устарела). Для свежих данных без cookie пользователь
   должен нажать «Refresh character» на странице профиля.

   ```bash
   uv run --project poe2brain python -I scripts/ninja_sync.py
   # с cookie, когда нужно обновить модель на стороне poe.ninja:
   uv run --project poe2brain python -I scripts/ninja_sync.py --refresh
   ```

   Основной скилл берётся из `--main-skill`, затем из `POE2_MAIN_SKILL` в `.env`, затем из
   `main_skill_requested` последнего `reports/ninja_sync.json`; если ничего не задано —
   скрипт остановится с понятной ошибкой. Явные параметры:

   ```bash
   uv run --project poe2brain python -I scripts/ninja_sync.py \
     --account <account-slug> --league <league-slug> --character <character-name> \
     --main-skill "Имя Скилла"
   ```

2. Скрипт создаёт/обновляет в каталоге отчётов (`POE2_REPORTS_DIR`, по умолчанию `reports/`):
   - `ninja_model_latest.json` — сырая модель poe.ninja;
   - `ninja_char<N>.xml` и `ninja_char<N>_code.txt` — при изменившемся PoB-экспорте;
   - `ninja_sync.log` и `ninja_sync.json` — замер PoB2, диффы и аудит.
   При ненулевом коде возврата прочитай вывод и `reports/ninja_sync.log` и покажи ошибку.

## Что проверить и доложить

Прочитай `reports/ninja_sync.log` (при необходимости `reports/ninja_sync.json`) и ответь
пользователю по-русски:

1. **Персонаж и снапшот:** уровень, класс/асценданси, `updatedUtc` модели, номер
   `ninja_charN` и изменился ли экспорт относительно предыдущего.
2. **Что изменилось:** экипировка по слотам, гемы/группы, узлы дерева и `AttributeOverride`.
   Если изменений нет — так и скажи.
3. **Замер PoB2:** запрошенный main skill и выбранная группа (`main skill requested: ... (group N)`),
   `total_dps` / `full_dps`, EHP, жизнь/ES/мана, `mana_net_sustain` (хватает ли маны),
   spirit, сопротивления, `attributes_met`, максимальные хиты.
4. **Аудит и предупреждения:** `dps_inflation_pct` с учётом того, что это сравнение с
   Pinnacle-боссом (не путать с дублями групп; сверяй `skill_groups` и `total_dps`),
   `unparsed_modifiers`, непромоделированные механики, дубли навыков (отдельный гем и
   версия от предмета), незакапченные резисты, нехватка маны, требования атрибутов.
5. **Что делать дальше:** конкретные исправления/покупки/замены, если аудит нашёл проблемы.

## Правила

- Не редактируй `poe2brain/` и не коммить `.env` или cookie.
- Не выдавай кэшированную модель за свежую: проверяй `updatedUtc` и строку
  `refresh-character -> HTTP ...` в логе.
- Скрипт уже запускает `audit_build`; при обычном запросе не дублируй аудит другими командами.
- Если менялся основной скилл, проверяй, что в логе посчитана нужная группа, а не сохранённая
  в XML `mainSocketGroup`.
- `POE2_SLOT`/`--slot` в этом сценарии не обязателен: снапшот сохраняется в слот
  `ninja_charN`, который затем используют остальные скиллы.
