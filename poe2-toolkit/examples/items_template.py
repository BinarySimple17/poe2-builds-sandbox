"""Template for `stash_price_eval.py --items-py`.

Copy this file, add one dict per item under ``ITEMS`` and translate Russian
in-game dumps into the English PoE2 Ctrl+C format shown in
``examples/item_example.txt``. Optional keys: ``name`` (report label).
"""

ITEMS = [
    {
        "name": "Example rare Iron Ring",
        "text": """Item Class: Rings
Rarity: Rare
Goldband
Iron Ring
--------
Requirements:
Level: 4
--------
Item Level: 12
--------
{ Implicit Modifier — Damage, Physical, Attack }
Adds 1 to 4 Physical Damage to Attacks
--------
+10 to maximum Life
+15% to Fire Resistance
+10% to Cold Resistance
""",
    },
]
