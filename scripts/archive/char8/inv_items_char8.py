"""English PoB2 item texts for candidates found in docs/items.txt (inventory, Dec 20).

Translated from the Russian in-game Ctrl+C dump. Only plausible upgrade candidates
for the level-37 Lightning Arrow Deadeye are kept.
"""

ITEMS = {
    # ---- helmets ----
    "helm_swathed_life": ("Helmet", """Rarity: RARE
Soul Crown
Swathed Cap
Unique ID: inv_helm19
Item Level: 29
LevelReq: 26
Implicits: 0
+35 to maximum Life
+1 to Level of all Minion Skills
4.3 Life Regeneration per second
+12 to Dexterity
"""),
    "helm_swathed_acc": ("Helmet", """Rarity: RARE
Storm Veil
Swathed Cap
Unique ID: inv_helm23
Item Level: 34
LevelReq: 26
Implicits: 0
+25 to maximum Life
+31 to Accuracy Rating
+11 to Dexterity
+8 to Intelligence
"""),
    # ---- body armour ----
    "body_shrouded": ("Body Armour", """Rarity: RARE
Fatal Skin
Shrouded Vest
Unique ID: inv_body35
Item Level: 22
LevelReq: 17
Implicits: 0
17% increased Evasion Rating
+13 to maximum Life
+12% to Fire Resistance
37% reduced Duration of Bleeding on You
+14 to Dexterity
"""),
    "body_marabout": ("Body Armour", """Rarity: RARE
Solar Saviour
Marabout Garb
Unique ID: inv_body11
Item Level: 17
LevelReq: 16
Implicits: 0
20% increased Evasion and Energy Shield
+12 to maximum Life
+13% to Cold Resistance
+10 to Dexterity
+16 to Stun Threshold
"""),
    # ---- gloves ----
    "gloves_bound": ("Gloves", """Rarity: RARE
Blessed Grip
Bound Bracers
Unique ID: inv_gloves9
Item Level: 33
LevelReq: 24
Implicits: 0
16% increased Evasion Rating
+13 to maximum Life
+33 to Evasion Rating
Adds 1 to 3 Physical Damage to Attacks
+12 to Dexterity
Gain 4 Life per Enemy Hit with Attacks
"""),
    "gloves_doubled_res1": ("Gloves", """Rarity: RARE
Fatal Palm
Doubled Gauntlets
Unique ID: inv_gloves36
Item Level: 33
LevelReq: 33
Implicits: 0
+40 to maximum Mana
+71 to Accuracy Rating
+11% to Cold Resistance
+16% to Lightning Resistance
"""),
    "gloves_doubled_res2": ("Gloves", """Rarity: RARE
Symbolic Grasp
Doubled Gauntlets
Unique ID: inv_gloves37
Item Level: 34
LevelReq: 33
Implicits: 0
+60 to Armour
+60 to Evasion Rating
+22 to maximum Mana
+11% to Fire Resistance
+18% to Cold Resistance
"""),
    # ---- boots ----
    "boots_embossed": ("Boots", """Rarity: RARE
Storm March
Embossed Boots
Unique ID: inv_boots21
Item Level: 19
Quality: 10
LevelReq: 16
Implicits: 0
+31 to maximum Mana
22% increased Evasion Rating
16% increased Evasion Rating
+19 to Stun Threshold
5.1 Life Regeneration per second
"""),
    "boots_rawhide": ("Boots", """Rarity: RARE
Tribal March
Rawhide Boots
Unique ID: inv_boots22
Item Level: 31
LevelReq: 20
Implicits: 0
+18 to maximum Mana
+67 to Evasion Rating
+7% to Fire Resistance
+13 to Dexterity
"""),
    "boots_wanderlust": ("Boots", """Rarity: UNIQUE
Wanderlust
Wrapped Sandals
Unique ID: inv_boots26
Item Level: 38
LevelReq: 11
Implicits: 0
20% increased Movement Speed
+14 to maximum Energy Shield
+5 to Dexterity
Your speed is unaffected by Slows
"""),
    # ---- quivers ----
    "quiver_broadhead": ("Weapon 2", """Rarity: RARE
Blessed War Arrows
Broadhead Quiver
Unique ID: inv_quiver27
Item Level: 33
LevelReq: 26
Implicits: 1
Adds 1 to 3 Physical Damage to Attacks
Adds 1 to 12 Lightning Damage to Attacks
Adds 5 to 8 Fire Damage to Attacks
23% increased Critical Hit Chance for Attacks
+17 to Dexterity
Gain 2 Mana per Enemy killed
"""),
    # ---- rings ----
    "ring_emerald": ("Ring", """Rarity: RARE
Dusky Rim
Emerald Ring
Unique ID: inv_ring1
Item Level: 38
LevelReq: 26
Implicits: 1
+141 to Accuracy Rating
Adds 4 to 7 Physical Damage to Attacks
15% increased Fire Damage
+14% to Cold Resistance
5.2 Life Regeneration per second
"""),
    "ring_topaz": ("Ring", """Rarity: RARE
Grieving Grip
Topaz Ring
Unique ID: inv_ring5
Item Level: 38
LevelReq: 20
Implicits: 1
+25% to Lightning Resistance
Adds 4 to 8 Cold Damage to Attacks
Adds 3 to 8 Physical Damage to Attacks
16% increased Chaos Damage
+20% to Lightning Resistance
9% increased Cast Speed
"""),
    "ring_storm_whorl": ("Ring", """Rarity: RARE
Storm Whorl
Iron Ring
Unique ID: inv_ring6
Item Level: 5
LevelReq: 12
Implicits: 1
Adds 1 to 4 Physical Damage to Attacks
+18 to Accuracy Rating
+29 to maximum Mana
+10% to Fire Resistance
1.6 Life Regeneration per second
"""),
    "ring_sapphire_leech": ("Ring", """Rarity: MAGIC
Lazuli Sapphire Ring of the Drained
Sapphire Ring
Unique ID: inv_ring38
Item Level: 33
LevelReq: 16
Implicits: 1
+25% to Cold Resistance
+28 to maximum Mana
5.45% of Physical Damage from Attacks Leeched as Mana
"""),
    # ---- belts ----
    "belt_chimera": ("Belt", """Rarity: RARE
Chimeric Buckle
Rawhide Belt
Unique ID: inv_belt12
Item Level: 30
LevelReq: 20
Implicits: 2
35% increased Life Recovery from Flasks
Has 2 Charm Slots
20% increased Mana Recovery from Flasks
+15 to Strength
3.5 Life Regeneration per second
13% reduced Charm Charges used
"""),
    "belt_phoenix_loyalty": ("Belt", """Rarity: RARE
Phoenix Loyalty
Wide Belt
Unique ID: inv_belt17
Item Level: 14
LevelReq: 14
Implicits: 2
28% increased Flask Charges gained
Has 1 Charm Slot
+19 to Armour
9% increased Mana Recovery from Flasks
7% increased Charm Charges gained
+10 to Strength
"""),
    # ---- amulet ----
    "amulet_igniferis": ("Amulet", """Rarity: UNIQUE
Igniferis
Crimson Amulet
Unique ID: inv_amulet0
Item Level: 35
LevelReq: 0
Implicits: 1
2.3 Life Regeneration per second
Grants Skill: Level 9 Warmth
+17% to Fire Resistance
26% increased Mana Regeneration Rate
25% increased Light Radius
Life Recovery from Regeneration is not applied
Every 4 seconds, Recover 4 Life for every 0.5 Life Recovery per second from Regeneration
"""),
}
