# Оценка новой порции предметов docs/items.txt (31 шт.)

Дата: 2026-12-22. Лига: Conquerors of Wraeclast. База: `ninja_char10` — Deadeye 43, Lightning Arrow.

База PoB2: **DPS 4,767**, **EHP 5,214**, life 1063, резисты 75/75/75/0, мана 335 (−11.4/с), дух 60/60, `attributes_met=true`.

Методика: `scripts/stash_price_eval.py` → Trade2 (ступени exact → ilvl±5/eff±10 → ilvl±10/eff±20 → ±40 → ±120; ilvl **не шире ±10**; затем отброс явных модов до 3 у rare; затем база+редкость ilvl±5/±10).

Цена — **взвешенная медиана** выставленных лотов: вес аналога `1 / (1 + |Δilvl|/10 + 1.5 × средняя относительная разница роллов)`, то есть более близкие по уровню и статам лоты влияют сильнее. `Точность` — эвристика `confidence_pct`: строгость ступени поиска (35%), размер выборки (20%), средняя похожесть (25%), разброс IQR (20%). Это не гарантия сделки.

Курс: 1 chaos = 10.913 ex, 1 alch = 1.038 ex.

## Главный вывод

Чистого апгрейда для текущего билда в новой порции нет. Ближайшие по смыслу:
- **#5 Dragon Wrap (Smuggler Coat, req 51)** — EHP +3.1%, но **нужен 51 уровень** (сейчас 43), а резисты падают до 57/75/66; не надеть и не апгрейд.
- **#22 Rune Mantle (Ancestral Mail, req 50)** — EHP +1.4%, но `attributes_met=false` (нужна сила 44) и резисты 57/75/66; не подходит.
- **#8 Crimson Amulet of Menace** — DPS +1.1%, но EHP −26.8%, резисты 60/68/75; не апгрейд.
- **#30 Gale Ornament (Time-Lost Emerald)** — самый дорогой лот порции (~30 ex / 2.75 chaos, точность 65%), но это jewel под Sand Disk/Herald/Accuracy, в PoB не мерялся и для текущего Lightning Arrow не усиливает билд.

## Таблица

| # | Предмет | Слот, треб. | Алхимия | Exalt | Chaos | Точность | Δ DPS | Δ EHP | Вердикт |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 0 | Viper Curtain (Anchorite Garb) | Body Armour, 33 | 0.7302 | 0.758 | 0.0695 | 67% | +0.0% | -27.6% | attrs=false; хуже |
| 1 | Arming Longsword of the Wrestler (Arming Longsword) | weapon.twosword, 45 | 0.9633 | 1.0 | 0.0916 | 76% | — | — | Двуручный меч, не слот билда |
| 2 | Foe Blast (Artillery Bow) | Weapon 1, 45 | 1.0 | 1.0381 | 0.0951 | 60% | -42.8% | +0.0% | нужен 45 ур.; хуже |
| 3 | Domination Snare (Rawhide Belt) | Belt, 30 | 0.7302 | 0.758 | 0.0695 | 72% | +0.0% | -11.0% | хуже |
| 4 | Rift Mantle (Scalper's Jacket) | Body Armour, 39 | 0.9633 | 1.0 | 0.0916 | 64% | +0.0% | -26.9% | attrs=false; хуже |
| 5 | Dragon Wrap (Smuggler Coat) | Body Armour, 51 | 0.9633 | 1.0 | 0.0916 | 75% | +0.0% | +3.1% | нужен 51 ур.; EHP↑, но; резисты 57/75/66/0 |
| 6 | Foe Spire (Druidic Staff) | Weapon 1, 32 | 0.7302 | 0.758 | 0.0695 | 66% | -100.0% | +0.0% | хуже |
| 7 | Spectre's Stellar Amulet of Nimbleness (Stellar Amulet) | Amulet, 26 | 0.9633 | 1.0 | 0.0916 | 76% | +0.0% | -20.4% | хуже |
| 8 | Crimson Amulet of Menace (Crimson Amulet) | Amulet, 4 | 0.9633 | 1.0 | 0.0916 | 84% | +1.1% | -26.8% | DPS↑, EHP↓ |
| 9 | Empyrean Whorl (Ruby Ring) | Ring 2, 30 | 0.7302 | 0.758 | 0.0695 | 72% | -6.5% | +0.3% | EHP↑, но; резисты 75/75/69/0 |
| 10 | Fleet Amethyst Ring (Amethyst Ring) | Ring 2, 20 | 0.9633 | 1.0 | 0.0916 | 85% | -6.5% | -8.4% | хуже |
| 11 | Topaz Ring (Topaz Ring) | Ring 2, 16 | 0.7302 | 0.758 | 0.0695 | 88% | -6.5% | -3.3% | хуже |
| 12 | Topaz Ring (Topaz Ring) | Ring 2, 16 | 0.7302 | 0.758 | 0.0695 | 89% | -6.5% | -3.3% | хуже |
| 13 | Beast Locket (Gold Amulet) | Amulet, 35 | 48.1667 | 50.0 | 4.5817 | 59% | +0.0% | -24.9% | хуже |
| 14 | Crimson Amulet of the Falcon (Crimson Amulet) | Amulet, 26 | 0.9633 | 1.0 | 0.0916 | 83% | +0.0% | -26.8% | хуже |
| 15 | Emerald Ring (Emerald Ring) | Ring 2, 26 | 0.7302 | 0.758 | 0.0695 | 83% | -6.5% | -12.1% | хуже |
| 16 | Unset Ring of the Fox (Unset Ring) | Ring 2, 44 | 0.7302 | 0.758 | 0.0695 | 88% | -6.5% | -12.1% | нужен 44 ур.; хуже |
| 17 | Pearl Ring of Eviction (Pearl Ring) | Ring 2, 35 | 0.9633 | 1.0 | 0.0916 | 71% | -6.5% | -9.7% | хуже |
| 18 | Grounding Charm (Grounding Charm) | flask.charm, 32 | 0.9633 | 1.0 | 0.0916 | 100% | — | — | Charm против шока (полезная утилита, PoB не моделирует) |
| 19 | Edge of Confluence (Arced Blade) | weapon.twosword, 27 | 0.9633 | 1.0 | 0.0916 | 91% | — | — | Уникальный двуручный меч, не слот билда |
| 20 | Cursecarver (Acrid Wand) | Weapon 1, 33 | 0.9633 | 1.0 | 0.0916 | 74% | -100.0% | +0.0% | attrs=false; хуже |
| 21 | Spiteful Floret (Nettle Talisman) | weapon.talisman, 5 | 3.8533 | 4.0 | 0.3665 | 64% | — | — | Уникальный талисман, не слот билда |
| 22 | Rune Mantle (Ancestral Mail) | Body Armour, 50 | 0.9633 | 1.0 | 0.0916 | 76% | +0.0% | +1.4% | нужен 50 ур.; attrs=false; EHP↑, но; резисты 57/75/66/0 |
| 23 | Doom Chant (Shrine Sceptre) | Weapon 1, 26 | 0.7302 | 0.758 | 0.0695 | 68% | -100.0% | +0.0% | attrs=false; хуже |
| 24 | Igniferis (Crimson Amulet) | Amulet, 0 | 1.9267 | 2.0 | 0.1833 | 89% | +0.0% | -21.7% | хуже |
| 25 | Gold Ring of the Starfish (Gold Ring) | Ring 2, 40 | 0.7302 | 0.758 | 0.0695 | 86% | -6.5% | -12.1% | хуже |
| 26 | Emerald of Stoutness (Emerald) | jewel, 0 | 0.9633 | 1.0 | 0.0916 | 88% | — | — | Jewel на stun threshold — не под текущий билд |
| 27 | Topaz Ring (Topaz Ring) | Ring 2, 16 | 0.7302 | 0.758 | 0.0695 | 90% | -6.5% | -3.3% | хуже |
| 28 | Gleaming Emerald Ring (Emerald Ring) | Ring 2, 36 | 0.9633 | 1.0 | 0.0916 | 89% | -1.8% | -12.1% | хуже |
| 29 | Radiating Lunar Amulet of the Bear (Lunar Amulet) | Amulet, 26 | 1.0 | 1.0381 | 0.0951 | 52% | +0.0% | -20.8% | хуже |
| 30 | Gale Ornament (Time-Lost Emerald) | jewel, 0 | 28.9 | 30.0 | 2.749 | 65% | — | — | Jewel под Sand Disk/Herald/Accuracy; не апгрейд, в PoB не мерялся |

## Нераспознанные моды (не участвовали в подборе цены/PoB)

- **#2 Foe Blast:** Bow Rain Skills fire 50% increased number of Projectiles
- **#19 Edge of Confluence:** Hits from your Sand Disks inflict 1 Wind Blade; Hits which inflict Wind Blades on Unique targets inflict +1 Wind Blade; Gain Sand-Ingrained after inflicting a total of 50 Wind Blades
- **#20 Cursecarver:** 41% more Spell Damage
- **#21 Spiteful Floret:** If you see the blushing tree of the northern woods,; remember: "Blossoms of red, the tree's been fed.; Blossoms of white, prepare for a fight."
- **#24 Igniferis:** Every 4 seconds, Recover 4 Life for every 0.5 Life Recovery per second from Regeneration
- **#30 Gale Ornament:** Notable Passive Skills in Radius also grant 3% increased Sand Disk Travel Distance

## Где остановился поиск цены

- **#0**: `base_rarity_ilvl+-5`, лотов 20 из 1028, средняя похожесть 0.5766, без весов медиана 0.758 ex.
- **#1**: `ilvl+-5_eff+-10`, лотов 20 из 23, средняя похожесть 0.5894, без весов медиана 1.0 ex.
- **#2**: `drop_mods_3of4explicit_ilvl+-5_eff+-10`, лотов 20 из 31, средняя похожесть 0.5643, без весов медиана 1.0381 ex.
- **#3**: `base_rarity_ilvl+-5`, лотов 20 из 4938, средняя похожесть 0.7734, без весов медиана 0.758 ex.
- **#4**: `drop_mods_3of4explicit_ilvl+-5_eff+-10`, лотов 20 из 29, средняя похожесть 0.5952, без весов медиана 1.0 ex.
- **#5**: `ilvl+-10_eff+-40`, лотов 20 из 40, средняя похожесть 0.542, без весов медиана 1.0 ex.
- **#6**: `base_rarity_ilvl+-5`, лотов 20 из 2354, средняя похожесть 0.541, без весов медиана 0.758 ex.
- **#7**: `drop_mods_1of2explicit_ilvl+-5_eff+-10`, лотов 20 из 72, средняя похожесть 0.6607, без весов медиана 1.0 ex.
- **#8**: `ilvl+-5_eff+-10`, лотов 20 из 75, средняя похожесть 0.6548, без весов медиана 1.0 ex.
- **#9**: `base_rarity_ilvl+-5`, лотов 20 из 9914, средняя похожесть 0.79, без весов медиана 0.758 ex.
- **#10**: `ilvl+-5_eff+-10`, лотов 20 из 34, средняя похожесть 0.6835, без весов медиана 1.0 ex.
- **#11**: `ilvl+-5_eff+-10`, лотов 20 из 389, средняя похожесть 0.6703, без весов медиана 0.758 ex.
- **#12**: `ilvl+-5_eff+-10`, лотов 20 из 371, средняя похожесть 0.7114, без весов медиана 0.758 ex.
- **#13**: `ilvl+-10_eff+-20`, лотов 12 из 12, средняя похожесть 0.5451, без весов медиана 50.0 ex.
- **#14**: `ilvl+-5_eff+-10`, лотов 20 из 102, средняя похожесть 0.6032, без весов медиана 1.0 ex.
- **#15**: `ilvl+-5_eff+-10`, лотов 20 из 239, средняя похожесть 0.7839, без весов медиана 0.758 ex.
- **#16**: `ilvl+-5_eff+-10`, лотов 20 из 158, средняя похожесть 0.6625, без весов медиана 0.758 ex.
- **#17**: `ilvl+-5_eff+-10`, лотов 20 из 21, средняя похожесть 0.616, без весов медиана 1.0 ex.
- **#18**: `exact`, лотов 20 из 27, средняя похожесть 1.0, без весов медиана 1.0 ex.
- **#19**: `ilvl+-5_eff+-10`, лотов 20 из 193, средняя похожесть 0.7988, без весов медиана 1.0 ex.
- **#20**: `drop_mods_4of5explicit_ilvl+-5_eff+-10`, лотов 20 из 57, средняя похожесть 0.7384, без весов медиана 1.0 ex.
- **#21**: `drop_mods_4of6explicit_ilvl+-5_eff+-10`, лотов 15 из 15, средняя похожесть 0.7589, без весов медиана 4.0 ex.
- **#22**: `drop_mods_3of9explicit_ilvl+-5_eff+-10`, лотов 20 из 178, средняя похожесть 0.6882, без весов медиана 1.0 ex.
- **#23**: `base_rarity_ilvl+-5`, лотов 20 из 1653, средняя похожесть 0.6289, без весов медиана 0.758 ex.
- **#24**: `ilvl+-5_eff+-10`, лотов 20 из 119, средняя похожесть 0.6965, без весов медиана 2.0 ex.
- **#25**: `ilvl+-5_eff+-10`, лотов 20 из 164, средняя похожесть 0.5616, без весов медиана 0.758 ex.
- **#26**: `ilvl+-5_eff+-10`, лотов 20 из 110, средняя похожесть 0.6547, без весов медиана 1.0 ex.
- **#27**: `ilvl+-5_eff+-10`, лотов 20 из 370, средняя похожесть 0.7375, без весов медиана 0.758 ex.
- **#28**: `ilvl+-5_eff+-10`, лотов 20 из 29, средняя похожесть 0.708, без весов медиана 1.0 ex.
- **#29**: `ilvl+-10_eff+-40`, лотов 12 из 12, средняя похожесть 0.5206, без весов медиана 2.0 ex.
- **#30**: `ilvl+-5_eff+-10`, лотов 10 из 10, средняя похожесть 0.7227, без весов медиана 21.826 ex.
