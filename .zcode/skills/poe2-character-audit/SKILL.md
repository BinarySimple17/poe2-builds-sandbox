---
name: poe2-character-audit
description: Синхронизировать персонажа Path of Exile 2 с poe.ninja через scripts/ninja_sync.py, пересчитать билд в headless PoB2 и провести аудит. Использовать, когда просят обновить/подтянуть персонажа, синхронизировать профиль poe.ninja, проверить текущий билд или сравнить его с прошлым снапшотом.
---

# PoE2: обновить персонажа с poe.ninja и провести аудит

## Параметры и секреты

- `POE_NINJA_ACCOUNT`, `POE_NINJA_LEAGUE`, `POE_NINJA_CHARACTER` хранятся в `F:/JAVA/POE2/.env`.
  Шаблон — `.env.example`; `.env` в `.gitignore`.
- Если `.env` отсутствует — скопируй `.env.example` в `.env`, впиши аккаунт/лигу/персонажа
  (или передай их разово через `--account`, `--league`, `--character`, `--url`).
- `POE_NINJA_COOKIE` (если есть) лежит только в `.env` или окружении. Никогда не печатай его,
  не копируй в `reports/`, логи, коммиты или ответ пользователю и не запускай `cat .env`.

## Запуск

1. Проверь наличие cookie, не раскрывая значение:

   ```bash
   grep -q '^POE_NINJA_COOKIE=.\+' F:/JAVA/POE2/.env && echo cookie-present || echo no-cookie
   ```

2. Если cookie есть и пользователь просит именно обновить модель poe.ninja — добавь `--refresh`.
   Если cookie нет — запускай без `--refresh` (скрипт возьмёт текущую модель poe.ninja и
   предупредит, если она устарела). В этом случае для свежих данных пользователь должен
   нажать «Refresh character» на странице профиля.

   ```bash
   cd F:/JAVA/POE2
   POE2BRAIN_CACHE_DIR="F:/JAVA/POE2/.cache" \
     uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/ninja_sync.py
   ```

   Основной скилл по умолчанию — `Lightning Arrow`; другой выбирается через
   `--main-skill "Имя Скилла"`. Явные параметры:

   ```bash
   ... python -I F:/JAVA/POE2/scripts/ninja_sync.py \
     --account <account-slug> --league <league-slug> --character <character-name>
   ```

3. Скрипт создаёт/обновляет:
   - `reports/ninja_model_latest.json` — сырая модель poe.ninja;
   - `reports/ninja_char<N>.xml` и `_code.txt` — при изменившемся PoB-экспорте;
   - `reports/ninja_sync.log` и `reports/ninja_sync.json` — замер PoB2, диффы и аудит.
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
