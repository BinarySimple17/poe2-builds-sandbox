# Gear shopping list — char8 (level 37 Lightning Arrow Deadeye)

Date: 2026-12-20. Source: live Trade2 listings collected for league
`Conquerors of Wraeclast`, rare items with required level <= 37. Prices are
from the live scan; check availability before buying.

## Spec / measurement condition

- Metric: PoB2 `total_dps` of `Lightning Arrow` group, `total_ehp`.
- Config: level 37 campaign, white mob at 10 m, not shocked,
  `resistancePenalty = -20` (same config used for char6/char7/char8 sync).
- Budget: 4 Exalted + 13 Regal + 7 Alchemy (≈ 25 ex equivalent at league rates).
- Character must remain legal: attributes met, required level <= 37, one group per skill.

## Baseline (char8, current gear)

- DPS 2,038 · EHP 1,151 · life 691 · ES 143 · evasion 168 (10% evade)
- Resistances 49 / 16 / 27 / 23 (fire/cold/lightning/chaos)
- Mana 327, net sustain -11.13/s
- Max hits: phys 848 / fire 1,635 / cold 993 / lightning 1,142 / chaos 990

## Recommended set A — with one free attribute-node swap

Cost: **4 ex + 6 regal + 1 alch**. Leaves 7 regal + 6 alch unused.

| Slot | Item | Base | Price | Key mods |
|---|---|---|---|---|
| Weapon 1 | **Damnation Arch** | Cultist Bow (req 33) | 1 alch | 41% inc phys; Adds 19-28 Fire; 54% inc Elemental Damage with Attacks; 33% inc Crit Chance; Leeches 5.51% phys as Mana |
| Weapon 2 | **Demon Impaler** | Sacral Quiver (req 36) | 1 regal | Adds 13-19 Fire + 9-16 Cold + 1-19 Lightning to Attacks; Gain 2 Life per Enemy Hit; Gain 28 Life per kill |
| Helmet | **Rage Shelter** | Hunter Hood (req 36) | 1 ex | +103 Evasion; 28% inc Evasion; +81 Life; +24 Mana; +18% Cold Res; 6.8 Life Regen |
| Body Armour | **Carrion Suit** | Serpentscale Coat (req 36) | 1 regal | 38% inc Evasion; +73 Life; +18% Fire Res; +11% Lightning Res; +68 Stun Threshold |
| Gloves | **Agony Hold** | Spined Bracers (req 33) | 1 ex | 24% inc Evasion; Adds 5-10 Physical to Attacks; +22% Lightning Res; +36 Life; +13% Cold Res; Gain 4 Mana/kill |
| Boots | **Havoc Hoof** | Lizardscale Boots (req 33) | 2 regal | 20% movespeed; 34% inc Evasion; +26 Mana; +7 Dex; +17% Cold Res |
| Ring 1 | **Fate Knuckle** | Prismatic Ring (req 35) | 2 regal | +8% all res implicit; Adds 4-5 Cold to Attacks; +72 Life; +18 Int; +22% Cold Res; 22% inc Mana Regen |
| Ring 2 | *keep current* | Phoenix Grasp Topaz Ring | 0 | current +23% light res implicit, Adds 1-18 Lightning, +35 Life, +13 Mana |
| Amulet | **Foe Gorget** | Bloodstone Amulet (req 36) | 1 ex | +31 Life implicit; +52 Accuracy; 29% inc Evasion; +109 Life; +15% Fire Res; +20% Cold Res |
| Belt | **Loath Cord** | Linen Belt (req 30) | 1 ex | 2 Charm Slots implicit; 33% inc Mana Recovery from Flasks; +80 Life; +21% Fire Res; +25% Lightning Res |

**One free node swap required for set A:** Foe Gorget has no Strength and the old
Blood Knuckle (+5 Str) and Apron of Emiran (+6 Str rune) are gone. Move one
`+5 to any Attribute` node from Dexterity to Strength (PoB XML: node `7526`
from `dexNodes` to `strNodes`). After swap: Str 22 / Dex 82 / Int 25 vs reqs
21 / 60 / 15.

### Result set A (PoB2 measure, campaign config)

- **DPS 3,366 (+65.2%)**; **EHP 5,226 (+354.2%)**
- Life 1,041 · ES 0 · **evasion 1,663 (52% evade, was 10%)**
- Resistances **75 / 75 / 75** fire/cold/lightning (overcap 2/13/4), chaos 0
- Mana 291, net sustain -11.63/s (essentially the same deficit as before -11.13)
- Max hits: phys 1,093 / fire 4,164 / cold 4,164 / lightning 4,164 / chaos 1,041
- Attributes met: true; unparsed modifiers: none

## Recommended set B — no tree respec (gear-only legality)

Same as set A with two item changes:
- Amulet: **Corruption Clasp** (Pearlescent Amulet, req 36, **2 regal**) instead of Foe Gorget
  (+10% all res implicit, +34 ES, +104 Life, +17 Strength, 9.1 Life Regen, 15% damage taken recouped as Mana)
- Body Armour: **Havoc Shell** (Scout's Vest, req 33, **1 ex**) instead of Carrion Suit
  (+22 Evasion, 19% inc Evasion, +67 Life, +21% Fire Res, +22% Cold Res, 3.8 Life Regen)

Cost: **4 ex + 7 regal + 1 alch**. Str 34 solves attribute requirement without
touching the tree.

- DPS 3,366 (+65.2%); EHP 4,828 (+319.6%); life 1,023; ES 34; evasion 1,318 (47% evade)
- Resistances 75 / 75 / 75 (overcap 0/25/3), chaos 0; attrs met: true
- Mana 291, net -11.63/s
- Max hits: phys 1,112 / fire 4,228 / cold 4,228 / lightning 4,228 / chaos 1,040

## Trade listing IDs (live scan)

- Damnation Arch — `1935cac83975d4430ea3e744283e15e6c83560ecb69a3a81c062ea83de631cfc`
- Demon Impaler — `af48dee3de15ec3001b4c7e972cac4e19e0f0a2db5e337e0ef4b9e06ccac333b`
- Rage Shelter — `fb161c5ee5f87faec62dd0051066bbf527eea8b9d3460662c3db06845e315567`
- Carrion Suit — `00f996d9586a26224dad5f6a7e3906c5e56db2410d7ba3cf8e4b4cd037d6a1e8`
- Havoc Shell — `1f4dc19e608093104dc761a13a111e1cb4d8cd963194c49bd85a288ed936bd1b`
- Agony Hold — `8a50332d9668c17e60aed46caf1b65fde7021a7174b21d6c65defbfe0354bcf9`
- Havoc Hoof — `7a403e2c28b07cbce90567407d22373c89c97739995610f4da85b27e9e7d6df3`
- Fate Knuckle — `a871e10f471bd5f10df81036484ed2a239061af3d72fb3b488cb4f26fec8cf73`
- Foe Gorget — `737fe62f5f35be8899eef11199f342316997bbc41a5ee3f2461508699f604d3b`
- Corruption Clasp — `f83c030dfe628da448951ad3c40e5e028769744ff854020714804b2768b82b8f`
- Loath Cord — `328b0f2c5c898f2d09057bf3d6b6517d81ec7f3bdef3e53bea024a1da90f80d2`

## Inventory (docs/items.txt) notes

- Best free option: **Grieving Grip (Topaz Ring)** — +5% DPS / +9.7% EHP when
  replacing Ring 1 alone, +45% lightning res; keep as spare, but in the final set
  Fate Knuckle is needed for Int/mana and Phoenix Grasp stays in Ring 2.
- Doubled Gauntlets #37 free gives evasion/res but loses ~5% DPS vs current gloves;
  Agony Hold is better for the final set.
- Igniferis remains only a fire-boss situational amulet (see previous eval).
- Other inventory armour pieces are weaker than the 1-2 currency trade upgrades.

## Extra checks

- **Splinterheart (Recurve Bow)** evaluated separately: 1 ex 136% roll gives
  1,739 DPS (-14.7% vs current); best 3-regal 153% + quality listing gives 1,961
  DPS (-3.8%); only 2-alch listing with Greater Iron + Greater Desert runes gives
  2,066 (+1.4%). Split towards +2 is clear-speed utility, not a DPS upgrade —
  skip it and use Damnation Arch (2,744 single-swap, +34.7%) or Mind Wing
  (2,938, +44.2% but mana drain worse).
- Mind Wing alternative: replacing Damnation Arch with Mind Wing (3 regal) raises
  DPS to 3,663 (+79.7%) but drops mana sustain to -17.13/s; only take it if you
  plan to manage mana with flasks/gear.
- Audit: `attributes_met: true`, `unparsed_modifiers: []` for both sets.
  The old standalone Guillotine group warning still shows in PoB — verify/remove
  the standalone Guillotine gem if not needed (body armour no longer grants it in
  the new sets).
- Chaos resistance falls to 0 because The Devouring Diadem (+19 chaos) is removed.
  If chaos is a concern, keep Diadem (lower evasion/EHP) or buy a chaos-res piece
  later; all elemental resistances are capped in campaign config.
- Audit's Pinnacle baseline still reports fire slightly below its stricter penalty
  (set A 52/75, set B 50/75 in audit warning); campaign config stats above show
  fire capped at 75. Account for this when entering maps/endgame.
