# Снайпер: Lightning Arrow Deadeye — пошаговый гайд (PoE2 1.0)

Билд собран и измерен движком, а не «по памяти»: headless Path of Building 2, коммит
`c5f803d8`, дерево `1_0`, патч `1.0.0`, лига Conquerors of Wraeclast.
Все цифры ниже воспроизводятся командами из раздела «Артефакты».

## 0. Как читать цифры

- **FullDPS** — сумма DPS всех скилл-групп с флагом «в общий DPS» (LA + Lightning Rod +
  Electrocuting Arrow + Magnetic Salvo). Это не «урон одной кнопки».
- **LA DPS** — вклад самой Lightning Arrow (главный клир-скилл).
- FullDPS здесь — **не дубли**: в билде 8 групп, у каждой свой скилл (LA, Lightning Rod,
  Electrocuting Arrow, Magnetic Salvo, Voltaic Mark, HoT, Wind Dancer, Mirage Deadeye),
  повторов одной группы нет.
- Конфиг замера: босс Pinnacle, враг шокирован, дистанция 12+ м (Far Shot), без frenzy charges.
- Аудит движка считает такой конфиг **инфлированным на +131%** относительно «устойчивого»
  (в упор, без шока). Поэтому у эндгейма две цифры:

| Условия | FullDPS | LA DPS |
|---|---|---|
| 12+ м, враг шокирован (целевой бой) | 199 168 | 61 174 |
| в упор (2–4 м), враг шокирован | 124 265 | — |
| в упор, без шока (честный минимум) | 86 068 | ~26 000 |

Дальше в гайде в таблицах этапов указан FullDPS в «целевом» конфиге (дальность + шок),
потому что играть вы будете именно так: шок ставит Electrocuting Arrow, стреляете с дистанции.
Цена этого выбора измерена отдельно (см. раздел 11): в упор `Point Blank` даёт на 20% больше,
чем `Far Shot`, а с 12+ м — на 7% меньше. Если реально стреляете в пакеты с 5–10 м, берите
`Point Blank` и считайте базой 149 325 в упор.

Бюджет пассивок: `(уровень − 1) + 2 за каждый квест с очками`. На 88 уровне это **111 очков**
(12 квестов × 2). Восемь очков асенданси считаются отдельно.

## 1. Скелет билда

- **Класс:** Ranger → **Deadeye**, вариант **Far Shot** (чем дальше, тем больше урона).
- **Асенданси по порядку:** Projectile Proximity Specialisation (Far Shot) → Endless Munitions →
  Gathering Winds → Mirage Deadeye. Очки дают триалы: 2 за первый (Акт 2, ~25 ур.),
  2 за второй (Акт 3), 2 за третий, 2 за четвёртый.
- **Скиллы:**
  - `Lightning Arrow` — клир (молния прыгает по целям);
  - `Lightning Rod` — бурст по одной цели (ставится под босса, стреляете в него LA);
  - `Electrocuting Arrow` — шок/электроокьюта и сильный одиночный удар (с 15 ур.);
  - `Magnetic Salvo` — вторая кнопка по боссу (с 53 ур.);
  - `Voltaic Mark` — метка на босса (с 23 ур.);
  - `Herald of Thunder` + `Wind Dancer` — дух-баффы (с 11 ур., второй — когда хватит духа).
- **Камни 1.0:** скилл-гем сам держит гнёзда (2 → 3 Lesser Jeweller → 4 Greater → 5 Perfect).
  Поддержки одноуровневые, максимум одна на категорию, каждая добавляет **+5 к требованию
  атрибута** скилла. Хроматики/фьюзинга нет — цвет не важен, важны гнёзда и атрибуты.

### Уровень скилл-гема по уровню персонажа

Гем нельзя поднять выше, чем позволяет требование по уровню персонажа (данные PoB2):

| Уровень персонажа | 12 | 24 | 35 | 50 | 62 | 75 | 88 |
|---|---|---|---|---|---|---|---|
| Макс. уровень LA/LR/EA/MS | 4 | 7 | 9 | 12 | 14 | 17 | 19 |

То есть на 88 уровне честный гем — **19**, а не 20 (20 требует 90 ур.). «+3 к уровню
снарядных скиллов» на луке поднимает эффективный уровень сверх этого — это работает.

### Квестовые награды, которые надо взять

Постоянные (чекбоксы): Акт 1 — Beira (+10% холод), King in the Mists (**+30 духа**),
Candlemass (+20 жизни); Акт 2 — Garukhan (+10% молния); Акт 3 — Ignagduk (**+30 духа**),
Blackjaw (+10% огонь); Акт 4 — Silent Hall (5% макс. маны); Акт 5 — Molten Shrine (5% макс. жизни),
Lythara (**+40 духа**). Итого 100 духа с кампании.

Выбор из списков: Medallion — **+1 слот амулета-чарма**; Venom Draught — **25% реген маны**;
Tawhoa — **+5 ловкости**; Tasalio — **+5 интеллекта**; Ngamahu — **+5 силы**;
Tribal Medicine — **30% брони/уклонения/ЭЩ**; Goddess of Justice — **30% восстановления маны
из фляг**; Seven Pillars — **+5 ко всем атрибутам**.

В данных PoB2 награды Acts 5–6 лежат под `Interlude 2` / `Interlude 3`: ключ `questAct 5Kriar VillageLythara` не существует и **молча игнорируется**, правильный — `questInterlude 3Kriar VillageLythara`. Список ключей смотри в `pob2/src/Data/QuestRewards.lua` (поля Description + Area + Info).

## 2. Пошаговый план

### Этап 1. Уровни 1–12 (Акт 1): 15 очков

**Скиллы.** С 1 уровня: `Lightning Arrow` + `Lightning Rod` (оба доступны сразу).
На 11 уровне — `Herald of Thunder` (30 духа, ровно те 30, что даёт King in the Mists).

**Камни/гнёзда.** Скилл-гемы 4 уровня (это максимум для 12 ур.), 2–3 гнезда:
- LA: `Innervate` + `Elemental Armament I`;
- LR: `Elemental Armament I` + `Concentrated Area`;
- HoT: без поддержек.

**Дерево (9 очков из 15).** Первые 7 очков: `Honed Instincts` + `Clean Shot` (снаряды, ближние цели).
Дальше от старта Рейнджера идём к `Vile Wounds` (2 очка) — это урон по
шокнутым/электрофицированным. Остальные очки по мере получения: следующий пик — `Catlike Agility`
(уклонение), он встанет на 13 уровне.

**Шмот (что искать, не покупая).** Лук — любой `Warden Bow` (11 ур.) с «increased Physical
Damage» и «Adds X to Y Lightning Damage»; колчан — `Fire Quiver`; шлем `Felt Cap`, тело
`Waxed Jacket`, перчатки `Firm Bracers`, сапоги `Laced Boots`, амулет `Jade Amulet`, кольца
`Iron Ring` + `Sapphire Ring`, пояс `Rawhide Belt`. На всех жёлтых вещах приоритет:
**жизнь → резисты → ловкость**. Атрибуты: на амулете +12 ловкости и +12 интеллекта (поддержки
поднимают требования).

**Цифры (измерено):** FullDPS 68, LA 44, жизнь 390, EHP 682, резисты 70/65/50.

### Этап 2. Уровни 13–24 (Акт 2): 27 очков

**Скиллы.** 15 ур. — `Electrocuting Arrow` (это ваш шок и одиночный урон). 23 ур. —
`Voltaic Mark`.

**Камни.** Гемы 7 уровня, 3–4 гнезда. Появляются поддержки tier II (uncut support 2):
`Elemental Armament II` **заменяет** `Elemental Armament I` (одна категория — одна поддержка),
у LA добавляется `Chain I` (молния чаще прыгает), у LR — `Concentrated Area`.

**Дерево.** `Catlike Agility` (уклонение, 13 ур.) → `Careful Aim` (18 ур.) →
`Heavy Ammunition` (20 ур.). По замеру этапа LA выросла с 44 до 302 DPS — в основном за счёт
уровня гема и базы лука, дерево добавляет сверху.

**Шмот.** Меняем базы на уровне акта: шлем `Lace Hood` (16), тело `Rhoahide Coat` (22),
перчатки `Bound Bracers` (16), сапоги `Embossed Boots` (16), колчан `Two-Point Quiver` (24),
пояс `Long Belt` (20), амулет `Jade Amulet`, кольца `Topaz Ring` + `Sapphire Ring`.
К концу акта резисты должны быть 70/75/75 (штраф акта 2 — минус 10%).

**Асенданси.** Первый триал (~25 ур.): 2 очка → `Projectile Proximity Specialisation`
(вариант Far Shot).

**Цифры:** FullDPS 795, LA 302, жизнь 788, EHP 1 588, резисты 70/75/75.

### Этап 3. Уровни 25–35 (Акт 3): 44 очка

**Скиллы.** Всё то же + второй триал: ещё 2 очка асенданси → `Endless Munitions`.

**Камни.** Гемы 9 уровня, 4–5 гнёзд. Появляются поддержки tier III: `Fork` и `Longshot II`
на LA (главный прирост урона), у LR — `Longshot II` + `Elemental Focus`, у EA —
`Longshot II`, `Elemental Focus`, `Deliberation`.

**Дерево.** `Primal Sundering` (27 ур., 9 очков) → `Careful Consideration` (34 ур., 9 очков,
уклонение). Порядок важен: сначала урон, потом защита — на 27 уровне у вас ~1 000 жизни,
уклонение ещё не спасает.

**Шмот.** `Hunter Hood` (33), `Scout's Vest` (33), `Spined Bracers` (33),
`Lizardscale Boots` (33), `Blunt Quiver` (33), `Sinew Belt` (32), `Stellar Amulet`,
кольца `Emerald Ring` + `Topaz Ring`. Резисты держим 75% (штраф акта 3 — минус 20%).

**Цифры:** FullDPS 5 469, LA 1 662, жизнь 1 062, EHP 2 346, резисты 65/70/75.

### Этап 4. Уровни 36–50 (Акт 4): 61 очко

**Скиллы.** 53 уровень ещё не наступил, поэтому набор прежний; на 36 ур. появляется
`Wind Dancer` (вторые 30 духа от Ignagduk).

**Камни.** Гемы 12 уровня, 5 гнёзд (Perfect Jeweller). LA: `Innervate`, `Elemental Armament II`,
`Fork`, `Longshot II`. LR: `Elemental Armament II`, `Concentrated Area`, `Longshot II`,
`Elemental Focus`. EA: `Elemental Armament II`, `Longshot II`, `Elemental Focus`, `Deliberation`.

**Дерево.** `Surging Currents` (38) → `Locked On` (42) → `Precision Salvo` (44) →
`Death from Afar` (49). Третий триал: +2 очка → `Gathering Winds`.

**Шмот.** `Corsair Cap` (45), `Corsair Vest` (45), `Fine Bracers` (45), `Flared Boots` (45),
`Serrated Quiver` (44), `Heavy Belt` (50), `Corona Amulet`, кольца `Gold Ring` + `Prismatic Ring`.
Резисты 75% (штраф акта 4 — минус 30%).

**Цифры:** FullDPS 22 175, LA 6 570, жизнь 1 340, EHP 3 341, резисты 75/75/75.

### Этап 5. Уровни 51–62 (Акт 5–6): 81 очко

**Скиллы.** 53 ур. — `Magnetic Salvo` (вторая кнопка по боссу). Четвёртый триал: +2 очка →
`Mirage Deadeye`.

**Камни.** Гемы 14 уровня, 5 гнёзд; поддержки tier IV–V по вкусу (Efficiency II — если не
хватает маны, см. раздел 5).

**Дерево.** `Catalysis` (51) → `Escape Velocity` (51) → `Forces of Nature` (54) →
`Staunch Deflection` (59) → `Frazzled` (61) → `Maiming Strike` (62).

**Шмот.** `Velvet Cap` (54), `Hardleather Coat` (58), `Hardened Bracers` (54),
`Leatherplate Boots` (54), `Volant Quiver` (58), `Utility Belt` (54), `Absent Amulet`,
кольца `Biostatic Ring` + `Two-Stone Ring`.

**Цифры:** FullDPS 60 589, LA 16 027, жизнь 1 699, EHP 4 922, резисты 76/76/64.

### Этап 6. Уровни 63–75 (карты): 98 очков

**Дерево.** `Battle-hardened` (65) → `Enduring Deflection` (71) → `Freedom of Movement` (73).

**Шмот.** `Plumed Cap` (61), `Exquisite Vest` (61), `Engraved Bracers` (61),
`Embroidered Boots` (61), `Visceral Quiver` (61), `Fine Belt` (61), `Scarlet Pendant`.
Штраф резистов теперь полный, минус 60% — держим 75/75/75 и начинаем набивать оверкап.

**Цифры:** FullDPS 111 073, LA 29 113, жизнь 2 158, EHP 7 152, резисты 76/76/61.

### Этап 7. Уровни 76–88 (эндгейм): 111 очков

**Дерево.** `Afterimage` (82, 9 очков) → `The Wild Cat` (87, 5 очков).
Итог: 58 очков в урон, 52 в защиту.

**Шмот.** Три бюджета — в разделе 4.

**Цифры:** FullDPS 199 168 / LA 61 174 в целевом конфиге; 86 068 / ~26 000 — в упор без шока.
Жизнь 2 548, EHP 11 306, уклонение 47%, дефлект 28%, резисты 75/75/75, хаос 20%.

## 3. Полный порядок дерева

Точки — накопленным итогом; «ур.» — минимальный уровень, на котором столько очков уже есть.

| Очки | Ур. | Узел | Стоимость | Тип |
|---|---|---|---|---|
| 7 | 8 | Honed Instincts + Clean Shot | +7 | урон |
| 9 | 10 | Vile Wounds | +2 | урон |
| 16 | 13 | Catlike Agility | +7 | защита |
| 21 | 18 | Careful Aim | +5 | урон |
| 23 | 20 | Heavy Ammunition | +2 | урон |
| 32 | 27 | Primal Sundering | +9 | урон |
| 41 | 34 | Careful Consideration | +9 | защита |
| 47 | 38 | Surging Currents | +6 | урон |
| 51 | 42 | Locked On | +4 | урон |
| 55 | 44 | Precision Salvo | +4 | урон |
| 60 | 49 | Death from Afar | +5 | урон |
| 62 | 51 | Catalysis | +2 | урон |
| 64 | 51 | Escape Velocity | +2 | защита |
| 69 | 54 | Forces of Nature | +5 | урон |
| 74 | 59 | Staunch Deflection | +5 | защита |
| 78 | 61 | Frazzled | +4 | урон |
| 81 | 62 | Maiming Strike | +3 | урон |
| 88 | 65 | Battle-hardened | +7 | защита |
| 94 | 71 | Enduring Deflection | +6 | защита |
| 96 | 73 | Freedom of Movement | +2 | защита |
| 105 | 82 | Afterimage | +9 | защита |
| 110 | 87 | The Wild Cat | +5 | защита |

Порядок получен жадной оптимизацией: на каждом шаге движок измерял прирост FullDPS/EHP
на очко и брал лучший вариант в рамках квоты «урон : защита». Поэтому в начале идут
урон-узлы, а защита добирается, когда база урона уже стоит.

## 4. Гир: три бюджета (эндгейм, 88 ур.)

Цены — живые лоты trade2 на момент замера (лига Conquerors of Wraeclast), предметы —
теоретические спеки, собранные под билд. Файлы: `items/sniper/{cheap,mid,good}_*.txt`,
все прошли `poe2 trade parse` без нераспознанных модов.

### Дешёвый (~5–20 ex, без обязательных покупок)

| Слот | База | Что важно |
|---|---|---|
| Лук | Artillery Bow | +2 к снарядным скиллам, inc phys, adds lightning, inc AS. Живой лот: **~5 ex** (медиана 5 ex, минимум 1 ex) |
| Колчан | Two-Point Quiver | +1 к снарядным, inc damage with bow skills, жизнь, резист |
| Шлем | Hunter Hood | жизнь, 2 резиста |
| Тело | Corsair Vest | жизнь, резист, ловкость |
| Перчатки | Fine Bracers | adds lightning to attacks, жизнь, резист |
| Сапоги | Flared Boots | 30% скорость, жизнь, 2 резиста |
| Амулет | Bloodstone Amulet | жизнь, ловкость, all res |
| Кольца | Topaz + Sapphire | жизнь + резист (молния/холод) |
| Пояс | Forking Belt | жизнь, резист, хаос |

### Средний (~1–2 div, теоретический)

Лук `Rider Bow`: 135% inc phys, adds 1–90 lightning, **+3 к снарядным**, 14% AS.
Колчан `Two-Point Quiver` +1 к снарядным, 35% damage with bow skills.
Остальные слоты — те же базы с более высокими роллами жизни (90–130) и резистов (31–36).

### Хороший (~7–12 div)

| Слот | База | Что важно |
|---|---|---|
| Лук | Warmonger Bow | 170% inc phys, adds 1–160 lightning, +3 к снарядным, 15% AS. Живой ориентир: **7–11 div** (медиана 11 div за сопоставимый лот) |
| Колчан | Volant Quiver | +1 к снарядным, 43% damage with bow skills |
| Шлем | Corsair Cap | 150 жизни, 36/36 резисты, ловкость |
| Тело | Wyrmscale Coat | 225 жизни, 36/41 резисты, ловкость |
| Перчатки | Barbed Bracers | adds lightning, 130 жизни, AS, резист |
| Сапоги | Dragonscale Boots | 30% скорость, 140 жизни, 2 резиста |
| Амулет | Jade Amulet | 120 жизни, +30 dex, +20 int, 16% all res, +40 духа |
| Кольца | Topaz + Sapphire | жизнь, резист, adds lightning/cold |
| Пояс | Sinew Belt | 160 жизни, резист, хаос |

Амулет с +20 интеллекта — не украшение: поддержка `Elemental Focus` и `Frost`-ветки требуют
интеллект, и без него билд невалиден (`attributes_met: false`). Запас по атрибутам тонкий
(+7 Int), при замене jewellery проверяйте требования.

### Кампанийный шмот по актам

Принцип: новая база каждые ~10 уровней, на всех жёлтых вещах — жизнь и резисты.
Акт 1: `Felt Cap` / `Waxed Jacket` / `Firm Bracers` / `Laced Boots` / `Jade Amulet`.
Акт 2: `Lace Hood` / `Rhoahide Coat` / `Bound Bracers` / `Embossed Boots` / `Two-Point Quiver`.
Акт 3: `Hunter Hood` / `Scout's Vest` / `Spined Bracers` / `Lizardscale Boots` / `Blunt Quiver`.
Акт 4: `Corsair Cap` / `Corsair Vest` / `Fine Bracers` / `Flared Boots` / `Serrated Quiver`.
Акт 5–6: `Velvet Cap` / `Hardleather Coat` / `Hardened Bracers` / `Leatherplate Boots` / `Volant Quiver`.

## 5. Мана — реальное узкое место

Движок считает ману без фляг: на 88 уровне LA стоит **80 маны за выстрел** при 1,86 атаки/с —
это 149 маны/с расхода против 26/с регена, то есть **−123/с**. Аудит помечает это как
«Unsustainable Mana».

Что реально помогает (проверено движком):

| Вариант | Урон | Мана/с |
|---|---|---|
| LA: Fork + Longshot II + Elemental Focus + Elemental Armament II | 199 168 | −123 |
| LA: Fork + Longshot II + **Efficiency II** + Elemental Armament II | 188 000 (−6%) | **−63** |

Плюс практика: мана-фляска (движок её не моделирует), «Gain X Mana per enemy killed» на луке
(на картах закрывает расход полностью), квест «30% mana recovery from flasks».
На боссе без аддов держите Efficiency II и пейте флягу — иначе LA не прокормить.

## 6. Защита — честно

- Evasion 47% + Deflection 28% — основной слой; на картах этого достаточно.
- **Phys max hit 2 633** — аудит ставит `[CRITICAL] Pinnacle Physical Slam One-Shot Risk`.
  Это плата за уклонение: тяжёлый физудар босса пробивает. Лечится жизнью на гире
  (T1 жизнь в каждом слоте) и дисциплиной: не стоять в слэмах.
- Хаос-резист 20% — мало. Приоритет: амулет/пояс/круг с хаосом.
- **Чармы: 0/6.** В 1.0 слоты чармов дают пояс (+1–2) и квест Medallion (+1).
  Ставьте Stun Charm и Freeze Charm — это дешёвая страховка от самых частых смертей.
- Corrupted Blood в 1.0 — «хранимый» дебафф с двойным тиком; лечится переполненным
  восстановлением жизни (фляска).

## 7. Ротация

1. `Voltaic Mark` на цель (метка).
2. `Electrocuting Arrow` — шок/электроокьюта, с него начинается весь урон по шокированным.
3. Клир: `Lightning Arrow` в пакеты, с дистанции (Far Shot).
4. Одиночная цель: `Lightning Rod` под босса + стрелять в него LA; на 53+ добавляется
   `Magnetic Salvo` как вторая кнопка.
5. Держите `Herald of Thunder` и `Wind Dancer` включёнными (60 духа из 140 доступных).

## 8. Что улучшать дальше

1. Лук: +3 снарядных с высоким pDPS и «Gain Mana per enemy killed» — главный множитель.
2. Амулет: +дух (40) и +интеллект, чтобы снять тонкий запас атрибутов.
3. Кольца/пояс: хаос-резист и жизнь.
4. Чармы (2–3 штуки) вместо пустых слотов.
5. Если хочется больше урона в босса — `Longshot II` и `Elemental Focus` уже стоят;
   следующий шаг — крит-гир (крит шанс на колчане/кольцах), но это уже другой бюджет.

## 9. Артефакты и проверка

- Билды: `builds/sniper_la_a1_l12.xml` … `builds/sniper_la_endgame.xml` + `_code.txt`.
- Замеры: `reports/sniper_stages.json`, `reports/sniper_endgame_snip_final.json`,
  `reports/sniper_tree_plan.json`, `reports/sniper_links.json`.
- Предметы: `items/sniper/*.txt` (все прогнаны `poe2 trade parse`).
- Скрипты: `scripts/sniper_lib.py` (движок/XML), `sniper_ref.py` (гир/линки/конфиг),
  `sniper_tree_opt.py` (оптимизация дерева), `sniper_stages.py` (этапы),
  `sniper_endgame.py`, `sniper_links.py`, `sniper_export.py`.

Перепроверить цифры:

```bash
export POE2BRAIN_CACHE_DIR="F:/JAVA/POE2/.cache"
cd F:/JAVA/POE2/poe2brain
uv run poe2 pob load ../builds/sniper_la_endgame.xml --slot check
uv run poe2 pob stats --slot check --json
uv run poe2 pob audit --slot check --full --json
```

## 10. Оговорки

- Числа PoB2 ≠ гарантия в игре: движок community-форк, часть механик (фляги, чармы,
  Corrupted Blood) не моделируется.
- Аудит честно показывает: инфляция +131% из-за дистанции и шока — это не «настоящий DPS
  в упор»; ориентируйтесь на 86k в упор без шока как на нижнюю границу.
- Стартовый шмот в кампании — реалистичные жёлтые вещи с жизнь+резисты; в реальном
  лиге-старте резисты будут ниже, добивайте их по мере выпадения.
- Пин PoB2 не двигать: числа сопоставимы только на `c5f803d8`, дерево `1_0`, патч `1.0.0`.

## 11. Сверка с внешним гайдом (conquestcapped)

Сверено по таблицам и тексту гайда conquestcapped «Lightning Arrow Deadeye» против замеров
движка. Совпало: порядок асенданси (PPS → Endless Munitions → Gathering Winds → Mirage Deadeye),
ротация (Electrocuting Arrow + Voltaic Mark + Frost Bomb на боссе, Lightning Arrow по пакам,
Herald of Thunder добивает), Concentrated Area на Lightning Rod, Deliberation как саппорт,
все постоянные квест-награды (100 духа: 30 + 30 + 40).

### 11.1 Вариант Projectile Proximity Specialisation

Гайд советует **Point Blank**, у нас **Far Shot**. Замер (эндгейм, враг шокирован):

| Дистанция | Far Shot | Point Blank |
|---|---|---|
| 5–30 м | 124 265 | **149 325** (+20%) |
| 60 м | **199 168** | 185 090 (−7%) |

Для паков и род-спама в упоре Point Blank лучше; Far Shot платит только с 12+ м.

### 11.2 Саппорты Lightning Arrow

- `Innervate`: 0% без баффа и **+28%** при активном «убил шокированного врага за 3 секунды»
  (210 → 268 на 15 ур.; 186 828 → 218 445 на эндгейме). На боссе без аддов — ноль.
- `Concentrated Area` в LA: **0%** (снаряд LA не area), работает только на Lightning Rod.
- `Fork`: движок оценивает в **0 DPS** — это покрытие паков, а не урон; в цифру не входит.
- Лучший набор по замеру на 60 м с баффом: `Longshot II + Elemental Focus + EA II + Innervate`
  = 232 876 против 199 168 у текущего (Fork вместо Innervate).

### 11.3 Квестовые ключи движка

В 1.0 награды Acts 5–6 лежат в данных как `Interlude 2` / `Interlude 3`. Если ключ не совпал с
`Data/QuestRewards.lua`, движок **молча игнорирует** награду. Починено: Lythara (+40 духа),
Molten Shrine (5% макс. жизни), Seven Pillars (+5 ко всем атрибутам), Medallion (+1 слот чарма,
строка с переводами строк и табуляцией). До фикса эндгейм недобирал 40 духа, 10 жизни и
5 атрибутов.

### 11.4 Очки оружия (Weapon Set Passive Skill Points)

Гайд перечисляет 15 квестов × 2 = 30 очков. Движок на пине `c5f803d8` знает 12 квестов = 24.
В нашем билде они **не распределены**: это отдельный набор пассивок для второго оружия,
к FullDPS основного набора он не добавляется.

### 11.5 Выбор из квестовых списков: гайд против нас

| Квест | Гайд | У нас | Что показал замер |
|---|---|---|---|
| Medallion | 30% заряды чармов | так же | без чарма в слоте статы не меняются |
| Venom Draught | 25% порог стана | 25% реген маны | реген даёт +5 маны/с (−122 против −127) |
| Tribal Medicine | 30% броня/укл/ЭЩ | так же | вариант Rakiata даёт +12 EHP — шум |
| Tawhoa | +5 dex | так же | запас dex 16 против 11 у резиста |
| Tasalio | +5% холод | +5 int | запас int 12 против 7; оверкап холода +24 → +29 |
| Ngamahu | +5% огонь | +5 str | сила даёт +10 жизни, запас силы 30 против 25 |
| Goddess of Justice | 30% жизнь из фляг | 30% мана из фляг | движок разницы не видит |

Итог: по 4 пунктам выбор совпал, по трём расхождения не дают численного перевеса ни одной
стороне — кроме Venom Draught, где реген маны важнее для голодного по мане билда.
