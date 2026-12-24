#!/usr/bin/env python3
"""
sprk GM CLI
Interact with the server emulator's cheat endpoints.

Usage (interactive menu):
    python gm.py

Usage (one-shot commands):
    python gm.py server http://127.0.0.1:8082
    python gm.py players [SEARCH]
    python gm.py export-players [--output players.csv]
    python gm.py account <ACCOUNT_ID>        -- save permanent player ID
    python gm.py --account-id 42 currency --gold 1000
    python gm.py allheroes [--level N] [--star N] [--transcend N]
    python gm.py unlock
    python gm.py currency [--gold N] [--gem N] [--stamina N]
    python gm.py hero <HERO_ID> [--level N] [--star N]
    python gm.py level <LEVEL>
    python gm.py reset [--keep-heroes]
    python gm.py festivals                   -- festival schedule status
    python gm.py festival <KEY> open|closed|auto [--hours N]
    python gm.py world-boss [protianus|mountain|xanadus|<INDEX>|auto] [--hours N]
    python gm.py name-tag list               -- Discord-style tags shown after names
    python gm.py name-tag create <NAME> <LABEL> [--icon FILE] [--text-color RRGGBB] [--bg-color RRGGBB]
    python gm.py name-tag update <NAME> [--label TEXT] [--icon FILE | --no-icon] [--text-color ..] [--bg-color ..]
    python gm.py name-tag delete <NAME>
    python gm.py name-tag members <NAME>
    python gm.py name-tag assign <NAME> [ACCOUNT_ID]   -- one tag per player; replaces theirs
    python gm.py name-tag remove [ACCOUNT_ID]

Config is saved to gm_config.json in the repository root.
Set SPRK_GM_KEY in your environment or enter it at the hidden prompt. Keys are not saved.
Use the private admin listener, not the game port or Cloudflare hostname.
"""

import contextlib
import sys
import os
import getpass
import json
import csv
import urllib.request
import urllib.parse
import urllib.error
import argparse
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Config persistence
# ---------------------------------------------------------------------------
CONFIG_FILE = Path(__file__).resolve().parents[1] / "gm_config.json"
DEFAULT_SERVER = "http://127.0.0.1:8082"


def normalize_server(server: str) -> str:
    server = server.strip().rstrip("/")
    if "://" not in server:
        server = "http://" + server
    return server


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text())
            return {"server": normalize_server(saved.get("server", DEFAULT_SERVER)), "account_id": saved.get("account_id")}
        except Exception:
            pass
    return {"server": DEFAULT_SERVER, "account_id": None}


def save_config(cfg: dict):
    CONFIG_FILE.write_text(json.dumps({"server": cfg["server"], "account_id": cfg.get("account_id")}, indent=2))


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def target(cfg):
    if not cfg.get("account_id"):
        raise ValueError("Select an AccountId before running a player command.")
    return {"AccountId": cfg["account_id"]}


def cmd_players(cfg, query="", after=0):
    pretty(post(cfg, "/cheat/players", {"Query": query, "After": after}))


def cmd_export_players(cfg, output="players.csv") -> bool:
    destination = Path(output)
    if destination.suffix.lower() not in (".csv", ".json"):
        print("  Export filename must end in .csv or .json.")
        return False
    if destination.is_dir():
        print(f"  Output path is a directory: {destination}. Choose a file name.")
        return False
    key = os.environ.get("SPRK_GM_KEY") or getpass.getpass("GM administrator key: ")
    if not key:
        print("An administrator key is required.")
        return False
    players, after = [], 0
    while True:
        page = post(cfg, "/cheat/players", {"Query": "", "After": after}, key=key)
        if not isinstance(page, dict) or not isinstance(page.get("Players"), list) or "NextAfter" not in page:
            print("  Export failed: missing or invalid player page. No export written.")
            return False
        rows = page["Players"]
        for row in rows:
            if isinstance(row, dict) and ("Online" not in row or "LastOnlineTime" not in row):
                print("  Export failed: this server does not report online status yet. "
                      "Deploy the updated server, then export again. No export written.")
                return False
            if (not isinstance(row, dict) or type(row.get("AccountId")) is not int
                    or row["AccountId"] <= after
                    or any(field not in row or row[field] is not None and not isinstance(row[field], str)
                           for field in ("Username", "Nickname", "LastOnlineTime"))):
                print("  Export failed: invalid player data. No export written.")
                return False
            if type(row["Online"]) is not bool:
                print("  Export failed: invalid player data. No export written.")
                return False
            after = row["AccountId"]
        players.extend(rows)
        next_after = page["NextAfter"]
        if next_after is None:
            break
        if not rows or type(next_after) is not int or next_after != after:
            print("  Export failed: invalid pagination cursor. No export written.")
            return False
    # Write to a temporary file beside the destination, then swap it in, so a
    # failed write never leaves a truncated export in place of an existing one.
    temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as stream:
            if destination.suffix.lower() == ".json":
                json.dump(players, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            else:
                writer = csv.DictWriter(stream, fieldnames=["AccountId", "Username", "Nickname", "Online", "LastOnlineTime"], extrasaction="ignore")
                writer.writeheader()
                writer.writerows(players)
        os.replace(temporary, destination)
    except OSError as exc:
        print(f"  Could not write export: {exc}")
        with contextlib.suppress(OSError):
            temporary.unlink()
        return False
    print(f"  Exported {len(players)} players to {destination.resolve()}")
    return True


def post(cfg: dict, path: str, fields: dict, *, key=None) -> dict:
    server = normalize_server(cfg["server"])
    if key is None:
        key = os.environ.get("SPRK_GM_KEY") or getpass.getpass("GM administrator key: ")
    if not key:
        print("An administrator key is required.")
        return {}
    url = server.rstrip("/") + path
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    req.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=15) as resp:
            body = resp.read().decode()
            try:
                return json.loads(body)
            except Exception:
                return {"raw": body}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"  HTTP {e.code}: {body}")
        return {}
    except urllib.error.URLError as e:
        print(f"  Connection error: {e.reason}")
        print(f"  Is the server running at {server}?")
        return {}


def pretty(data: dict):
    if not data:
        return
    print(json.dumps(data, indent=2))


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_maxheroes(source_url, output_db):
    """Create an isolated, reproducible combat fixture without altering the source.

    Clones the source database (a copy, not the live one: CREATE DATABASE ...
    TEMPLATE needs it idle) into a new database on the same server, then edits
    the clone. Needs psycopg: pip install "psycopg[binary]".
    """
    try:
        import psycopg
    except ImportError:
        raise RuntimeError('maxheroes needs psycopg: pip install "psycopg[binary]"') from None
    base, _, source_name = source_url.rpartition('/')
    source_name = source_name.split('?')[0]
    if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}', output_db) or output_db == source_name:
        raise ValueError("Output must be a new database name (lowercase letters, digits, _), different from the source")
    with psycopg.connect(f'{base}/postgres', autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{output_db}" TEMPLATE "{source_name}"')
    output = Path(f'{output_db}.fixture.json').resolve()
    root = Path(__file__).resolve().parents[1]
    shop = json.loads((root / 'server/tables/HeroShopSupport.json').read_text(encoding='utf-8'))
    ext = json.loads((root / 'server/tables/ExtensionSupport.json').read_text(encoding='utf-8'))
    inv = json.loads((root / 'server/tables/InventorySupport.json').read_text(encoding='utf-8'))
    star = max(shop['Stars'], key=lambda r: (r['Transcended'], r['Star']))
    equipment = {r['ItemIndex']: r for r in ext['EquipItem']}
    details = {r['DetailIndex']: r for r in ext['EquipItemDetail']}
    with psycopg.connect(f'{base}/{output_db}') as db:
        heroes = db.execute('SELECT account_id,hero_index FROM heroes').fetchall()
        report = dict(source=source_name, output=output_db, test_only=True, heroes=[])
        for account, hero in heroes:
            creature = shop['Heroes'].get(str(hero))
            if not creature:
                continue
            level = star['MaxHeroLevel']
            skill = min(level, 91)
            db.execute('UPDATE heroes SET level=%s,star=%s,transcend=%s,exp=0,skill_level_1=%s,skill_level_2=%s,skill_level_3=%s,skill_level_4=%s WHERE account_id=%s AND hero_index=%s',
                       (level,star['Star'],star['Transcended'],skill,skill,skill,skill,account,hero))
            old = db.execute('SELECT data FROM hero_details WHERE account_id=%s AND hero_index=%s',(account,hero)).fetchone()
            extra = json.loads(old[0]) if old else {}
            for slot in range(1,5): extra[f'SkillExtend{slot}'] = int(shop['Constants']['MaxSkillExtend'])
            choices, spent = [], 0
            budget = sum(creature['GetTranscendSkillPoint'] or [])
            for wanted in creature.get('TranscendRecommend1') or []:
                for tier in range(1,6):
                    skills = creature.get(f'TranscendSkill{tier}') or []
                    if wanted not in skills: continue
                    pos = skills.index(wanted); code = tier * 10 + pos
                    cost = creature[f'ReqSkillPoint{tier}'][pos]
                    if code not in choices and spent + cost <= budget and not (tier == 3 and any(c//10==3 and c%10//2==pos//2 for c in choices)):
                        choices.append(code); spent += cost
            extra.update(ApplySkillPage=1, TranscendSkillPage1=json.dumps(choices))
            # Rune pages, rather than legacy equipment rune columns, are used by this game version.
            groups = (["RUNE_VITALITY"] * 3 if creature['TagType'] in (3,5)
                      else ["RUNE_FIERCE"] * 3) + ["RUNE_STAMINA", "RUNE_LIFE"]
            rune_page = []
            for rune_slot, group in enumerate(groups, 1):
                candidates = [r for r in ext['RuneItem'] if r['GroupCode'] == group
                              and rune_slot in r['SlotTypes']]
                if not candidates: raise ValueError(f'No compatible rune for slot {rune_slot}')
                rune = max(candidates, key=lambda r: (inv['Items'][str(r['ItemIndex'])]['Grade'],
                                                     'LEGEND_RUNE' in (r.get('Tag') or []), -r['ItemIndex']))
                rune_page.append(dict(HeroIndex=hero,RunePage=1,SlotNum=rune_slot,
                                      ItemIndex=rune['ItemIndex'],EquipItemSlotIndex=0))
            other_pages = [r for r in extra.get('HeroRunePageInfos', []) if r.get('RunePage') != 1]
            extra.update(ApplyRunePage=1, HeroRunePageInfos=rune_page + other_pages)

            db.execute('INSERT INTO hero_details(account_id,hero_index,data) VALUES(%s,%s,%s) ON CONFLICT(account_id,hero_index) DO UPDATE SET data=excluded.data',(account,hero,json.dumps(extra)))
            loadout = {1:1000+hero,7:103000+hero,8:102000+hero,9:101000+hero,10:104000+hero}
            for part in (2,3,4,6):
                candidates = [r for r in equipment.values() if r['PartType']==part and r['Tier']==8
                              and creature['TagType'] in (r.get('TagType') or [])
                              and r['EquipCode'][0].endswith('_8_6_2')]
                if not candidates: raise ValueError(f'No T8 dragon equipment for hero {hero}, part {part}')
                # Ring provides HP for tanks/healers; earrings provide attack for damage dealers.
                preferred = 'RING' if creature['TagType'] in (3,5) else 'EARRING'
                candidates.sort(key=lambda r:(preferred not in r['EquipCode'][0],r['ItemIndex']))
                loadout[part] = candidates[0]['ItemIndex']
            equipped = []
            for part,item in sorted(loadout.items()):
                meta = equipment.get(item)
                if not meta: raise ValueError(f'Missing equipment {item}')
                detail = details[meta['DetailIndex']]
                eq_level = min(level, detail['MaxLevel']) if detail['MaxLevelByHero'] and detail['MaxLevel'] else detail['MaxLevel']
                slot = db.execute('INSERT INTO equip_items(account_id,item_index,star,level,identified,rune_slot_count) VALUES(%s,%s,%s,%s,1,%s) RETURNING slot_index',
                                  (account,item,detail['MaxStar'],eq_level,meta['MaxRuneCount'])).fetchone()[0]
                available = list(meta.get('OptionIndex') or [])
                for group in meta.get('OptionGroupIndex') or []: available.extend(inv['OptionGroups'].get(str(group),[]))
                available = list(dict.fromkeys(available))
                # Prefer attack, HP, crit and speed when those rolls are legal for this item.
                available.sort(key=lambda v:([1,2,5,8].index(v//100) if v//100 in [1,2,5,8] else 10,v))
                for i,option in enumerate(available[:detail['OptionCount']],1):
                    db.execute(f'UPDATE equip_items SET option_index_{i}=%s,option_step_{i}=%s WHERE slot_index=%s',
                               (option,inv['Options'][str(option)]['Steps'],slot))
                db.execute(f'UPDATE heroes SET equip_item_slot_index_{part}=%s WHERE account_id=%s AND hero_index=%s',(slot,account,hero))
                if part == 1 and meta['IsOpenSoulWeapon']:
                    soul = dict(EquipItemSlotIndex=slot,ItemIndex=item,
                                Grade=max(r['Grade'] for r in ext['SoulWeaponUpgrade']),
                                ReinforceLevel=max(r['ReinforceLevel'] for r in ext['SoulWeaponReinforce']),
                                ReinforceRatio=0,Exp=0,OptionRatio1=500,OptionRatio2=500,
                                OptionBonusRatio1=0,OptionBonusRatio2=0,RenewOptionCount=0,
                                CreatedTime='2026-10-01 00:00:00')
                    db.execute('INSERT INTO extension_state(account_id,kind,idx,data) VALUES(%s,%s,%s,%s) ON CONFLICT(account_id,kind,idx) DO UPDATE SET data=excluded.data',
                               (account,'soul',slot,json.dumps(soul)))
                equipped.append(dict(part=part,item=item,star=detail['MaxStar'],level=eq_level))
            report['heroes'].append(dict(account=account,hero=hero,level=level,star=star['Star'],transcend=star['Transcended'],skill=skill,perks=choices,runes=rune_page,equipment=equipped))
        # GM equipment must leave room for ordinary battle rewards.
        max_extend = max(r['EquipItemExtendCount'] for r in inv['Extensions'] if r['InventoryType'] == 0)
        for account in sorted({account for account, _ in heroes}):
            db.execute('INSERT INTO inventory_settings(account_id,inventory_extend) VALUES(%s,%s) ON CONFLICT(account_id) DO UPDATE SET inventory_extend=excluded.inventory_extend', (account,max_extend))
        report['inventory_extend'] = max_extend
    report['scope'] = 'Max core hero progression, skill extensions, recommended perks within native budget, 5-star UW/UT, T8 dragon gear, A2/20 soul weapons. Top-grade compatible attack/HP rune page. Existing artifacts retained.'
    output.write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(database=output_db,heroes=len(report['heroes']),report=str(output))))

def cmd_allheroes(cfg, level=90, star=5, transcend=5):
    print(f"\n>> Grant all heroes (level={level}, star={star}, transcend={transcend}) ...")
    result = post(cfg, "/cheat/allheroes", {
        **target(cfg),
        "Level": level,
        "Star": star,
        "Transcend": transcend,
    })
    pretty(result)
    if "HeroesAdded" in result:
        print(f"\n  Added {result['HeroesAdded']} heroes, upgraded {result.get('HeroesUpgraded', 0)} owned heroes.")


def cmd_uwut(cfg):
    print("\n>> Equip UW + UT1-4 on all heroes ...")
    result = post(cfg, "/cheat/uwut", {
        **target(cfg),
    })
    pretty(result)
    if "SlotsEquipped" in result:
        print(
            f"\n  Equipped {result['SlotsEquipped']} slots across {result['HeroesProcessed']} heroes.")


def cmd_unlock(cfg):
    print("\n>> Unlock all chapters (1-11) + skip tutorials + set team level 90 ...")
    result = post(cfg, "/cheat/unlock", {
        **target(cfg),
    })
    pretty(result)


def cmd_currency(cfg, gold=0, gem=0, stamina=0):
    if gold == 0 and gem == 0 and stamina == 0:
        print("  Nothing to add (all values are 0).")
        return
    print(
        f"\n>> Add currency (gold={gold:,}, gem={gem:,}, stamina={stamina:,}) ...")
    result = post(cfg, "/cheat/currency", {
        **target(cfg),
        "Gold": gold,
        "Gem": gem,
        "Stamina": stamina,
    })
    pretty(result)
    if "NewGold" in result:
        print(
            f"\n  New balances â€” Gold: {result['NewGold']:,}  Gem: {result['NewGem']:,}  Stamina: {result['NewStamina']:,}")


def cmd_hero(cfg, hero_id, level=1, star=1):
    print(f"\n>> Add hero {hero_id} (level={level}, star={star}) ...")
    result = post(cfg, "/cheat/hero", {
        **target(cfg),
        "HeroId": hero_id,
        "Level": level,
        "Star": star,
    })
    pretty(result)


def cmd_level(cfg, level):
    print(f"\n>> Set team level to {level} ...")
    result = post(cfg, "/cheat/level", {
        **target(cfg),
        "Level": level,
    })
    pretty(result)


def cmd_festivals(cfg):
    result = post(cfg, "/cheat/festivals", {})
    for f in result.get("Festivals", []):
        state = "OPEN  " if f.get("Open") else "closed"
        when = f"until {f['End']}" if f.get("Open") else f"next {f.get('NextBegin')}"
        forced = f"  [GM {f['Override']['Mode']}]" if f.get("Override") else ""
        print(f"  {state} {f['Key']:<18} {when}{forced}")


def cmd_festival(cfg, key, mode, hours=24):
    """Server-wide override for testing; players see it at their next login."""
    print(f"\n>> Festival {key}: {mode} ({hours} h) ...")
    result = post(cfg, "/cheat/festivals", {"Key": key, "Mode": mode.capitalize(), "Hours": hours})
    for f in result.get("Festivals", []):
        if f.get("Key") == key:
            pretty(f)


WORLD_BOSSES = {"mountain": 3, "protianus": 4, "xanadus": 5}
WORLD_BOSS_NAMES = {3: "Mountain Fortress", 4: "Protianus", 5: "Xanadus"}


def cmd_world_boss(cfg, boss=None, hours=24):
    """Show the World Boss, or force one over the weekly rotation for testing."""
    payload = {}
    if boss is not None:
        index = 0 if boss == "auto" else WORLD_BOSSES.get(boss.lower())
        if index is None:
            index = int(boss)
        payload = {"Index": index, "Hours": hours}
    result = post(cfg, "/cheat/world-boss", payload)
    name = lambda i: WORLD_BOSS_NAMES.get(i, f"#{i}")
    forced = result.get("Forced")
    print(f"  Active: {name(result.get('Active'))}" + (f"  [GM until {forced['Until']}]" if forced else "  (rotation)"))
    print(f"  Rotation this week: {name(result.get('Rotation'))}")
    print("  Players see a change the next time they open the World Boss.")


def cmd_reset(cfg, keep_heroes=False):
    print(f"\n>> Reset account (keep_heroes={keep_heroes}) ...")
    result = post(cfg, "/cheat/reset", {
        **target(cfg),
        "KeepHeroes": "true" if keep_heroes else "false",
    })
    pretty(result)


NAME_TAG_ICON_SIDE = 64          # icons are shrunk to this many pixels per side
NAME_TAG_ICON_SERVER_MAX = 128   # the server refuses larger icons
NAME_TAG_ICON_SERVER_BYTES = 64 * 1024


def png_size(data: bytes):
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return None


def prepare_icon(path: str) -> str:
    """Read an image, shrink it to a small PNG and return it as base64.

    With Pillow (pip install pillow) any common format (PNG, JPG, WEBP, GIF...)
    is accepted, transparent margins are trimmed and it is scaled down to fit
    64x64, keeping its aspect ratio. Without Pillow, only a PNG that is already
    small enough can be sent (the game also shrinks icons when it shows them).
    """
    import base64
    import io
    data = Path(path).read_bytes()
    try:
        from PIL import Image
    except ImportError:
        size = png_size(data)
        if size and max(size) <= NAME_TAG_ICON_SERVER_MAX and len(data) <= NAME_TAG_ICON_SERVER_BYTES:
            return base64.b64encode(data).decode()
        raise ValueError(f"Install Pillow (pip install pillow) to shrink this icon, or supply a PNG of at most "
                         f"{NAME_TAG_ICON_SERVER_MAX}x{NAME_TAG_ICON_SERVER_MAX} px and {NAME_TAG_ICON_SERVER_BYTES // 1024} KiB.")
    with Image.open(io.BytesIO(data)) as source:
        image = source.convert("RGBA")
    bbox = image.getbbox()          # trim fully transparent margins
    if bbox:
        image = image.crop(bbox)
    image.thumbnail((NAME_TAG_ICON_SIDE, NAME_TAG_ICON_SIDE), Image.LANCZOS)
    if min(image.size) < 8:         # the server needs at least 8 px per side
        canvas = Image.new("RGBA", (max(image.width, 8), max(image.height, 8)), (0, 0, 0, 0))
        canvas.paste(image, ((canvas.width - image.width) // 2, (canvas.height - image.height) // 2))
        image = canvas
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    print(f"  Icon shrunk to {image.width}x{image.height} px ({len(out.getvalue()):,} bytes).")
    return base64.b64encode(out.getvalue()).decode()


def show_tag(tag: dict):
    icon = "icon" if tag.get("HasIcon") else "no icon"
    print(f"  {tag['Name']:<16} [{tag['Label']}]  text #{tag['TextColor']}  bg #{tag['BackgroundColor']}  "
          f"{icon}  {tag.get('Members', 0)} player(s)")


def cmd_name_tag(cfg, action, name=None, label=None, icon=None, no_icon=False,
                 text_color=None, bg_color=None, account=None):
    """Name tags are managed only here (GM). Players see changes the next time
    a screen loads the name; tagged players see their own after logging in again."""
    fields = {"Action": "unassign" if action == "remove" else action}
    if name is not None:
        fields["Name"] = name
    if label is not None:
        fields["Label"] = label
    if text_color is not None:
        fields["TextColor"] = text_color
    if bg_color is not None:
        fields["BackgroundColor"] = bg_color
    if no_icon:
        fields["RemoveIcon"] = "true"
    elif icon:
        try:
            fields["Icon"] = prepare_icon(icon)
        except (OSError, ValueError) as exc:
            print(f"  Icon not usable: {exc}")
            return
    if action in ("assign", "remove"):
        if account is None:
            if not require_account(cfg):
                return
            account = cfg["account_id"]
        fields["AccountId"] = account
    result = post(cfg, "/cheat/name-tag", fields)
    if not result:
        return
    if action == "list":
        tags = result.get("Tags", [])
        if not tags:
            print("  No name tags yet. Create one: python gm.py name-tag create <NAME> <LABEL> --icon FILE")
        for tag in tags:
            show_tag(tag)
    elif action in ("create", "update"):
        show_tag(result["Tag"])
    elif action == "delete":
        print(f"  Deleted {result['Deleted']} (removed from {result['Unassigned']} player(s)).")
    elif action == "members":
        for m in result.get("Members", []):
            print(f"  {m['AccountId']:>8}  {m['Nickname'] or '':<20} since {m['AssignedAt']}")
        if not result.get("Members"):
            print("  Nobody has this tag.")
    elif action == "assign":
        print(f"  Account {result['AccountId']} now has name tag {result['Tag']}. Others see it the next time a "
              "screen loads that name; the player sees their own after their next login.")
    elif action == "remove":
        removed = result.get("Removed")
        print(f"  Removed name tag {removed} from account {result['AccountId']}." if removed
              else f"  Account {result['AccountId']} had no name tag.")


# ---------------------------------------------------------------------------
# Interactive menu
# ---------------------------------------------------------------------------
def require_account(cfg) -> bool:
    if not cfg.get("account_id"):
        print("\n  No player selected. Find a player with: python gm.py players")
        print("    python gm.py account <ACCOUNT_ID>")
        return False
    return True


def prompt_int(label: str, default: int) -> int:
    raw = input(f"  {label} [{default}]: ").strip()
    return int(raw) if raw else default


def interactive(cfg):
    print("\n========================================")
    print("  sprk GM CLI")
    print("========================================")
    print(f"  Server  : {cfg['server']}")
    print(f"  Account : {cfg.get('account_id') or '(not selected)'}")
    print()

    MENU = [
        ("1", "Grant all heroes",                 "allheroes"),
        ("2", "Equip all UW/UT on heroes",         "uwut"),
        ("3", "Unlock all chapters + tutorials",  "unlock"),
        ("4", "Add currency",                     "currency"),
        ("5", "Add a single hero",                "hero"),
        ("6", "Set team level",                   "level"),
        ("7", "Reset account",                    "reset"),
        ("9", "Change server URL",                "server"),
        ("a", "Select account ID", "account"),
        ("p", "Find players", "players"),
        ("e", "Export all players", "export-players"),
        ("n", "Name tags", "name-tag"),
        ("q", "Quit",                             "quit"),
    ]

    for key, label, _ in MENU:
        print(f"  [{key}] {label}")

    choice = input("\n  > ").strip().lower()
    action = next((a for k, _, a in MENU if k == choice), None)

    if action is None or action == "quit":
        return

    # Commands that need an account
    if action not in ("server", "quit", "account", "players", "export-players", "name-tag"):
        if not require_account(cfg):
            return

    if action == "allheroes":
        level = prompt_int("Level", 90)
        star = prompt_int("Star", 5)
        transcend = prompt_int("Transcend (0-5, needs 5 stars)", 5 if star == 5 else 0)
        cmd_allheroes(cfg, level, star, transcend)

    elif action == "uwut":
        cmd_uwut(cfg)

    elif action == "unlock":
        cmd_unlock(cfg)

    elif action == "currency":
        gold = prompt_int("Gold to add", 999999)
        gem = prompt_int("Gems to add", 9999)
        stamina = prompt_int("Stamina to add", 999)
        cmd_currency(cfg, gold, gem, stamina)

    elif action == "hero":
        raw = input("  Hero ID: ").strip()
        if not raw.isdigit():
            print("  Invalid hero ID.")
            return
        hero_id = int(raw)
        level = prompt_int("Level", 80)
        star = prompt_int("Star", 5)
        cmd_hero(cfg, hero_id, level, star)

    elif action == "level":
        level = prompt_int("Team level", 90)
        cmd_level(cfg, level)

    elif action == "reset":
        confirm = input("  Type YES to confirm account reset: ").strip()
        if confirm != "YES":
            print("  Cancelled.")
            return
        keep = input("  Keep heroes? [y/N]: ").strip().lower() == "y"
        cmd_reset(cfg, keep)

    elif action == "players":
        cmd_players(cfg, input("  Username, nickname or account ID (blank lists first 100): ").strip())
    elif action == "export-players":
        output = input("  Output file (.csv or .json) [players.csv]: ").strip() or "players.csv"
        cmd_export_players(cfg, output)
    elif action == "name-tag":
        interactive_name_tag(cfg)
    elif action == "account":
        account = prompt_int("Account ID", 0)
        if account <= 0:
            print("Account ID must be positive.")
            return
        cfg["account_id"] = account
        save_config(cfg)
    elif action == "server":
        raw = input(f"  Server URL [{cfg['server']}]: ").strip()
        if raw:
            cfg["server"] = normalize_server(raw)
            save_config(cfg)
            print(f"  Server updated.")


def interactive_name_tag(cfg):
    print("  [l] List  [c] Create  [u] Update  [d] Delete  [m] Members  [a] Assign  [r] Remove from player")
    choice = input("  > ").strip().lower()
    ask = lambda label: input(f"  {label}: ").strip() or None
    if choice == "l":
        cmd_name_tag(cfg, "list")
    elif choice == "c":
        cmd_name_tag(cfg, "create", ask("Name (handle, e.g. wao)"), ask("Label (shown text, up to 8 characters)"),
                     icon=ask("Icon image file (blank: none)"), text_color=ask("Text colour RRGGBB (blank: FFFFFF)"),
                     bg_color=ask("Background colour RRGGBB (blank: 2B2D31)"))
    elif choice == "u":
        name = ask("Name")
        icon = ask("New icon file (blank: keep, - : remove)")
        cmd_name_tag(cfg, "update", name, ask("New label (blank: keep)"), icon=None if icon == "-" else icon,
                     no_icon=icon == "-", text_color=ask("Text colour (blank: keep)"),
                     bg_color=ask("Background colour (blank: keep)"))
    elif choice == "d":
        name = ask("Name")
        if name and input(f"  Type YES to delete {name} and remove it from every player: ").strip() == "YES":
            cmd_name_tag(cfg, "delete", name)
    elif choice == "m":
        cmd_name_tag(cfg, "members", ask("Name"))
    elif choice == "a":
        account = prompt_int("Account ID", cfg.get("account_id") or 0)
        cmd_name_tag(cfg, "assign", ask("Name"), account=account)
    elif choice == "r":
        cmd_name_tag(cfg, "remove", account=prompt_int("Account ID", cfg.get("account_id") or 0))


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="gm.py",
        description="sprk GM cheat CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--server", help="Private admin URL, e.g. http://192.168.1.27:8082")
    p.add_argument("--account-id", type=int, help="Target permanent account ID for this command")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("account", help="Save target account ID").add_argument("id", type=int)
    sub.add_parser("server", help="Save private admin URL").add_argument("url")
    players = sub.add_parser("players", help="Search account ID, username or nickname")
    players.add_argument("query", nargs="?", default="")
    players.add_argument("--after", type=int, default=0)
    export = sub.add_parser("export-players", help="Export all player IDs, usernames, nicknames and online status")
    export.add_argument("--output", default="players.csv", help=".csv or .json output file, overwritten if it exists (default: players.csv)")
    sub.add_parser("festivals", help="Show festival schedule status")
    fest = sub.add_parser("festival", help="Force a festival open or closed for testing, or return it to its dates")
    fest.add_argument("key")
    fest.add_argument("mode", choices=["open", "closed", "auto"])
    fest.add_argument("--hours", type=int, default=24)
    wb = sub.add_parser("world-boss", help="Show the World Boss, or force one over the rotation for testing")
    wb.add_argument("boss", nargs="?", help="protianus, mountain, xanadus, an index, or auto")
    wb.add_argument("--hours", type=int, default=24)
    nt = sub.add_parser("name-tag", help="Manage Discord-style name tags shown after player names")
    nts = nt.add_subparsers(dest="tag_action", required=True)
    nts.add_parser("list", help="List name tags")
    c = nts.add_parser("create", help="Create a name tag")
    c.add_argument("name", help="Handle used by these commands (a-z, 0-9, - and _)")
    c.add_argument("label", help="Text shown in the tag, up to 8 characters (e.g. WAO)")
    u = nts.add_parser("update", help="Change a name tag; unspecified parts are kept")
    u.add_argument("name")
    u.add_argument("--label")
    u.add_argument("--no-icon", action="store_true", help="Remove the icon")
    for tag_parser in (c, u):
        tag_parser.add_argument("--icon", help="Image file, shrunk to fit 64x64 PNG (Pillow needed for non-PNG or large images)")
        tag_parser.add_argument("--text-color", help="RRGGBB (default FFFFFF)")
        tag_parser.add_argument("--bg-color", help="RRGGBB (default 2B2D31)")
    nts.add_parser("delete", help="Delete a name tag and remove it from every player").add_argument("name")
    nts.add_parser("members", help="List players with a name tag").add_argument("name")
    a = nts.add_parser("assign", help="Give a player a name tag (replaces their current one)")
    a.add_argument("name")
    a.add_argument("account", type=int, nargs="?", help="Account ID (default: the selected account)")
    r = nts.add_parser("remove", help="Remove a player's name tag")
    r.add_argument("account", type=int, nargs="?", help="Account ID (default: the selected account)")
    mh = sub.add_parser('maxheroes', help='Create a separate max-core-hero raid test database')
    mh.add_argument('--source-url', required=True, help='PostgreSQL URL of a database copy to clone')
    mh.add_argument('--output-db', required=True, help='Name of the new fixture database (same server)')

    ah = sub.add_parser("allheroes", help="Grant all 103 core heroes")
    ah.add_argument("--level", type=int, default=90)
    ah.add_argument("--star",  type=int, default=5)
    ah.add_argument("--transcend", type=int, default=5, help="0-5, needs --star 5 (default 5 = T5)")

    sub.add_parser("uwut", help="Equip UW + UT1-4 on all heroes")

    sub.add_parser("unlock", help="Unlock chapters 1-11 + skip tutorials")

    cur = sub.add_parser("currency", help="Add currency")
    cur.add_argument("--gold",    type=int, default=0)
    cur.add_argument("--gem",     type=int, default=0)
    cur.add_argument("--stamina", type=int, default=0)

    h = sub.add_parser("hero", help="Add a single hero by ID")
    h.add_argument("hero_id", type=int)
    h.add_argument("--level", type=int, default=80)
    h.add_argument("--star",  type=int, default=5)

    lv = sub.add_parser("level", help="Set team level")
    lv.add_argument("level", type=int)

    rs = sub.add_parser("reset", help="Reset account")
    rs.add_argument("--keep-heroes", action="store_true", default=False)

    return p


def main():
    cfg = load_config()
    parser = build_parser()

    # No args â†’ interactive menu
    if len(sys.argv) == 1:
        try:
            interactive(cfg)
        except KeyboardInterrupt:
            print()
        return

    args = parser.parse_args()
    if args.server:
        cfg["server"] = normalize_server(args.server)
    if args.account_id is not None:
        if args.account_id <= 0: parser.error("Account ID must be positive")
        cfg["account_id"] = args.account_id
    if args.command == "server":
        cfg["server"] = normalize_server(args.url)
        save_config(cfg)
        return
    if args.command == "account":
        if args.id <= 0: parser.error("Account ID must be positive")
        cfg["account_id"] = args.id
        save_config(cfg)
        return
    if args.command == "players":
        cmd_players(cfg, args.query, args.after)
        return
    if args.command == "export-players":
        if not cmd_export_players(cfg, args.output):
            sys.exit(1)
        return

    if args.command == "festivals":
        cmd_festivals(cfg)
        return
    if args.command == "festival":
        cmd_festival(cfg, args.key, args.mode, args.hours)
        return
    if args.command == "world-boss":
        cmd_world_boss(cfg, args.boss, args.hours)
        return

    if args.command == "name-tag":
        cmd_name_tag(cfg, args.tag_action, getattr(args, "name", None), getattr(args, "label", None),
                     icon=getattr(args, "icon", None), no_icon=getattr(args, "no_icon", False),
                     text_color=getattr(args, "text_color", None), bg_color=getattr(args, "bg_color", None),
                     account=getattr(args, "account", None))
        return

    if args.command == 'maxheroes':
        cmd_maxheroes(args.source_url, args.output_db)
        return

    if not cfg.get("account_id"):
        print("No player selected. Run: python gm.py players, then python gm.py account <ACCOUNT_ID>")
        sys.exit(1)

    if args.command == "allheroes":
        cmd_allheroes(cfg, args.level, args.star, args.transcend if args.star == 5 else 0)
    elif args.command == "uwut":
        cmd_uwut(cfg)
    elif args.command == "unlock":
        cmd_unlock(cfg)
    elif args.command == "currency":
        cmd_currency(cfg, args.gold, args.gem, args.stamina)
    elif args.command == "hero":
        cmd_hero(cfg, args.hero_id, args.level, args.star)
    elif args.command == "level":
        cmd_level(cfg, args.level)
    elif args.command == "reset":
        cmd_reset(cfg, args.keep_heroes)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
