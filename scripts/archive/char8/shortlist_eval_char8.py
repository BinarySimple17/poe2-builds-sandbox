"""Evaluate a hand-picked shortlist of live trade listings in PoB2 on char8.

  uv run --project F:/JAVA/POE2/poe2brain python -I F:/JAVA/POE2/scripts/shortlist_eval_char8.py
"""
import json
import sys

sys.path.insert(0, "F:/JAVA/POE2/scripts")
sys.path.insert(0, "F:/JAVA/POE2/poe2brain/src")

import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402

XML = "F:/JAVA/POE2/reports/ninja_char8.xml"
CAND = "F:/JAVA/POE2/reports/market_candidates_char8.json"
OUT = "F:/JAVA/POE2/reports/shortlist_eval_char8.json"
CFG = S.stage_config(37)
CFG.update({"enemyIsBoss": "None", "enemyDistance": 10, "conditionEnemyShocked": False,
            "resistancePenalty": -20})

# slot -> listing_ids
SHORTLIST = {
    "Body Armour": [
        "7a850e87cfbe905e76807eca1484d02900b5514c482f4f9e964980d99b67f9b3",  # Glyph Pelt 2re
        "c5a6caadbd8f51c44abccff1438eb11bb5a13cef50f1f9d09726082796970aea",  # Viper Pelt 1ex
        "1f4dc19e608093104dc761a13a111e1cb4d8cd963194c49bd85a288ed936bd1b",  # Havoc Shell 1ex
        "939ec092ad8b3ea12e6f12369dbc2271b470ac756919cd6288edee12d643af47",  # Tempest Salvation 1ex
        "00f996d9586a26224dad5f6a7e3906c5e56db2410d7ba3cf8e4b4cd037d6a1e8",  # Carrion Suit 1re
        "b5855d3a89740c6211ba7c10e69665a900c8408bef98d8c28a93bad8e4d35bbe",  # Brimstone Wrap 1re
        "203e649529380bd02ab9f30fa6f31f25ca15f383c53a0362118e4352fec31906",  # Victory Wrap 2re
    ],
    "Helmet": [
        "fb161c5ee5f87faec62dd0051066bbf527eea8b9d3460662c3db06845e315567",  # Rage Shelter 1ex
        "f178dc3099ed9bc480881962cb586c3ba773f2e5658ede325554f01cca081e62",  # Rage Horn 1ex
        "e86c95124e54e06c6956a0fb539bdfd9bf6068cddcb5a6836fc6b004f16d2858",  # Rage Keep 1ex
        "46a5ef6100f6295e6a4ace805ba43deafd167d6a1d349dd495cb7547383c2b31",  # Oblivion Veil 3re
        "bdb9d43416291101f8c0ff1ae85fe4c8b9ec74ae7fe853fe0c3c3193bd2410f3",  # Armageddon Horn 1ex
        "f6ee5746dc29a92d6ad9c43db1b7f49f63fd12b596b5f96b819779efafcfb5be",  # Storm Cowl 1ex
    ],
    "Gloves": [
        "8a50332d9668c17e60aed46caf1b65fde7021a7174b21d6c65defbfe0354bcf9",  # Agony Hold 1ex
        "d29bf59ad67a31a6b7c232098e0fe75f85dd3f1af5a2498fa1b1dfa212d32b59",  # Viper Touch 1ex
        "9192566ccb668e315052b7b56865a3d4bcfc7f0932b80d3e1e00b39c93044cc6",  # Morbid Grip 1ex
        "013359c55767996f6d2d3fd2abd206e2cc425e8c464d908d854f6a2b420f447f",  # Gloom Grasp 1ex
        "8133ada9f7c3a676bc1072433496252dd2c8795a0b2989f90766e2fe57841f68",  # Glyph Grip 1ex
        "cf91f2c1d3fe9eddbb10ae65305635154a79cc9642c3fc87b61e16ffeb27c6a3",  # Soul Nails 1ex
        "1a175d03f4387ae06b8f3b731615d12a65bd9bd24d235c423542b4d079e12716",  # Gloom Talons 2re
        "2c6156b155af8121f8d4ef84ae3a66dc1e66098ba7167cd3546273a99faf0cb9",  # Corruption Talons 6al
    ],
    "Boots": [],
    "Ring 1": [
        "2dea140a8a5eaf790881601a59ce5dd35f617172fc66d05bcf52f0a1189abc7b",  # Sol Turn 1ex
        "45ba76db24ef40046261ea0f20d5b26b9e69ec7fb6de08bcd492b7bcf08c5ec9",  # Soul Finger 1ex
        "b8e373a6cea1f276c53f0acbb1e7ee00aa5a8816ae20e224c4d69c437a2f6172",  # Eagle Finger 2re
        "90d96ecf1117e089f81edd05e0cf730d52324c327ae145d04aca78b9cae15e8d",  # Beast Grip 2al
        "a071f78516fe6deca00a8e72c6485c696bc83b2d39eb4174cd2689ed08e2df77",  # Hate Eye 1ex
        "fbd74fc6487388e26a22bda35abb295962d914d8160edfd8f5faa6b45edebbda",  # Woe Hold 1ex
        "9da09808162de7cc0131898c1bb333236b89ca36da0da5ddafb19d3a8e0e8eeb",  # Wrath Eye 1ex
        "a871e10f471bd5f10df81036484ed2a239061af3d72fb3b488cb4f26fec8cf73",  # Fate Knuckle 2re
        "f7f442c524a8238dc156fb1469ab66f06788bcc0666875ebd25a3f3948742fbc",  # Sol Nail 3al
    ],
    "Amulet": [
        "737fe62f5f35be8899eef11199f342316997bbc41a5ee3f2461508699f604d3b",  # Foe Gorget 1ex
        "5f00f52d164eb60f37f9ae1be7641e694968f70cca2e311d75a291e968e9176f",  # Storm Heart 1ex
        "f2f673103677b609c731b3c643291a67a3092b776a109e468a79d812a61047dc",  # Miracle Torc 1ex
        "f83c030dfe628da448951ad3c40e5e028769744ff854020714804b2768b82b8f",  # Corruption Clasp 2re
        "15eff59694d9be6d79492280b50b9d54379aeee63fb12edb57d4c0cb6a5f7af3",  # Onslaught Locket 3re
        "b4c00c6d9a8823ede3973f180a37ef02ffded55c40ccddd82367514f569b1f43",  # Blight Choker 2re
        "fee9ff79bf53bedfb9ba92a9f63cfa267720deee2ff8b88a25c103ff786047a9",  # Empyrean Heart 1ex
        "c7f16a7795f1dd99658f56c8f47f9aa13597907ff86a451953b4658ac26aaa6c",  # Brood Idol 1ex
    ],
    "Belt": [
        "328b0f2c5c898f2d09057bf3d6b6517d81ec7f3bdef3e53bea024a1da90f80d2",  # Loath Cord 1ex
        "3804d6740444358070040c50267420044827d150fd0fd9a44c2e25330c385eed",  # Dire Twine 1ex
        "07b6aef1b483141ae78657dfddaa95324896a02134e71f5fa31a5ff0c245497a",  # Havoc Trap 2ex
        "28ed5cadf2fcaec1a669c9c330e33dd0c6707e7ba9d21ad72eec09d2eda9da73",  # Spirit Cord 1ex
        "f84220b528822d7daf22041e962247a68c4794cc2e69c028a4d540951c95cebd",  # Honour Lash 1ex
        "9931c4c7dad348a4ef90f61732cb10ad02ec5445a6f9d6d1a3a771babc757277",  # Onslaught Snare 2ex
    ],
    "Weapon 2": [
        "badce2f699591c70f43f2867d85e9742260089fcceb861126de6ae2d28f07950",  # Spirit Skewer 1ex
        "19d1da81d80d5cfd53685462e70373a2a2a88f0bcf5bab713f85ce1ea28a9b1a",  # Horror Barb 1ex
        "65d37dbb757be2d66415c18a5a1382c260a96f7af7cdb96b846625c611553749",  # Vengeance Spire 1ex
        "1109c8043b627e77bd9a9bf15f7ca51690e3dde0d3aedd7743b8af8f55783a88",  # Torment Hail 1ex
        "06c7db496afdab55bc3610c6b1e897dd5c3cd16aadb01d0ccc2a46417e9e1dae",  # Gloom Impaler 1ex
        "bb9448364a42cbdf72f666d8f8f5a8ab3bd8158ad21b67a24ae3ed65c7ced363",  # Agony Barb 1ex
        "3dafb3dce555c48468c5884441ce21a8f3296029364dfa199cb3aa72cc490659",  # Hypnotic Spear 1ex
        "0e783218b1a35a1ebb5086e03d602c9a426ebf3a4b9b66727363b068538bcaa7",  # Loath Spire 1ex
        "d24782a2be4f940403ed90e3c2297570a062cfb4fefb5717050ebd492930a4e8",  # Phoenix Flight 1ex
    ],
}


def vals(a):
    return {k: a.get(k) for k in (
        "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
        "fire_resist", "cold_resist", "lightning_resist", "chaos_resist", "mana",
        "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
        "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex",
        "req_int", "attack_cast_speed", "crit_chance", "crit_multiplier",
        "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit")}


def load_char(svc):
    xml = open(XML, encoding="utf-8").read()
    L.load(svc, "char8_eval", xml)
    saved = L.summary(svc.get_stats(slot="char8_eval"))
    for k, v in (saved.get("skill_groups") or {}).items():
        if v == "Lightning Arrow":
            svc.bridge.call("load_build_xml", {"slot": "char8_eval", "xml": xml,
                                               "name": "char8_eval", "skillGroup": int(k)})
            break
    svc.set_config(CFG, slot="char8_eval")
    return L.summary(svc.get_stats(slot="char8_eval"))


def main():
    data = json.load(open(CAND, encoding="utf-8"))
    by_id = {}
    for slot, rows in data["candidates"].items():
        for r in rows:
            by_id[r["listing_id"]] = (slot, r)

    svc = L.service()
    base = load_char(svc)
    base_v = vals(base)
    L.log("BASE", {k: round(base_v[k], 3) if isinstance(base_v.get(k), float) else base_v[k]
                   for k in ("total_dps", "total_ehp", "life", "energy_shield", "evasion",
                             "evade_chance", "fire_resist", "cold_resist", "lightning_resist",
                             "chaos_resist", "mana", "mana_net_sustain")})
    try:
        out = json.load(open(OUT, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        out = {"baseline": base_v, "items": {}}
    out["baseline"] = base_v
    for slot, ids in SHORTLIST.items():
        for lid in ids:
            if lid in out["items"]:
                continue
            if lid not in by_id:
                L.log("missing id", lid)
                continue
            sslot, r = by_id[lid]
            try:
                rep = svc.what_if(slot="char8_eval", equip_items={slot: r["pob_text"]},
                                  set_config=CFG)
                d = rep.model_dump(mode="json")
                a = d.get("after_stats") or d.get("after") or {}
                v = vals(a)
                d_dps = (v["total_dps"] / base_v["total_dps"] - 1) * 100
                d_ehp = (v["total_ehp"] / base_v["total_ehp"] - 1) * 100
                line = (f"{slot:<12} {r['name']:<20} {r['price_amount']:g}{r['price_currency'][:2]} "
                        f"dps={round(v['total_dps']):>5} ({d_dps:+5.1f}%) "
                        f"ehp={round(v['total_ehp']):>5} ({d_ehp:+5.1f}%) life={round(v['life'] or 0):>3} "
                        f"ev={round(v['evasion'] or 0):>4} ev%={round(v['evade_chance'] or 0):>2} "
                        f"res={round(v['fire_resist'] or 0)}/{round(v['cold_resist'] or 0)}/"
                        f"{round(v['lightning_resist'] or 0)}/{round(v['chaos_resist'] or 0)} "
                        f"mana={round(v['mana'] or 0):>3} m/s={round(v['mana_net_sustain'] or 0,2):>6} "
                        f"attrs={v['attributes_met']} str={round(v['str_total'] or 0)}")
                L.log(line)
                out["items"][lid] = {
                    "slot": slot, "name": r["name"], "base": r["base"],
                    "price_amount": r["price_amount"], "price_currency": r["price_currency"],
                    "price_exalted": r["price_exalted"], "req_level": r["req_level"],
                    "mods": r["mods"], "pob_text": r["pob_text"], "line": line, **v,
                    "dps_pct": round(d_dps, 1), "ehp_pct": round(d_ehp, 1),
                }
                tmp = OUT + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(out, fh, ensure_ascii=False, indent=1)
                import os
                os.replace(tmp, OUT)
            except Exception as e:  # noqa: BLE001
                L.log("ERROR", slot, r["name"], type(e).__name__, e)
    L.log("done", len(out["items"]))


if __name__ == "__main__":
    main()
