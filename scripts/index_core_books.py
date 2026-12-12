"""Index names and rules links from saved public 2024 core-book listings."""

import argparse
import html
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urljoin, urlsplit, urlunsplit


DDB = "https://www.dndbeyond.com/"
ROLL20 = "https://roll20.net/"
ARMOR = {"shield", "padded armor", "leather armor", "studded leather armor", "hide armor", "chain shirt",
         "scale mail", "breastplate", "half plate armor", "ring mail", "chain mail", "splint armor", "plate armor"}
GEAR_ROW = re.compile(
    r'<a class="link" href="(?P<link>/equipment/[^"?#]+)"[^>]*>\s*(?P<name>[^<]+)</a>'
    r'(?P<badge>.*?)class="list-row-name-secondary-text">\s*(?P<type>[^<]+)</div>'
    r'.*?list-row-cost-primary-text">\s*(?P<cost>[^<]*)</div>'
    r'.*?list-row-weight-primary-text">\s*(?P<weight>[^<]*)</div>', re.DOTALL
)
MAGIC_ROW = re.compile(
    r'<div class="row item-name">\s*<span class="name">\s*<a class="link" href="(?P<link>/magic-items/[^"?#]+)"[^>]*>'
    r'\s*<span[^>]*>(?P<name>[^<]+)</span>\s*</a>(?P<flags>.{0,400}?)'
    r'<span class="rarity">\s*(?P<rarity>[^<]*)</span>\s*</div>\s*'
    r'<div class="row item-type">\s*<span class="type">\s*(?P<type>[^<]+)</span>', re.DOTALL
)
CONTENTS_LINK = re.compile(r'<span class="section-title">\s*<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL)
TAGS = re.compile(r'<[^>]+>')
TRINKET_SOURCE = DDB + "sources/dnd/br-2024/creating-a-character#Trinkets"
SRD_MAGIC_SOURCE = DDB + "sources/dnd/br-2024/magic-items-a-z"
DMG_RULES = ROLL20 + "compendium/dnd5e/Rules:"
TRINKET_NAMES = """Preserved Goblin Hand
Moonlit Crystal
Foreign Gold Coin
Diary in an Unknown Language
Untarnished Brass Ring
Glass Chesspiece
Skull-Marked Knucklebone Dice
Nightmare Idol
Cut Lock of Hair
Deed to Unknown Land
Block of Unknown Material
Needle-Pierced Rag Doll
Unidentified Beast Tooth
Oversized Dragonlike Scale
Vivid Green Feather
Divination Card with Your Portrait
Smoke-Filled Orb
Red-Shelled Egg
Bubble Pipe
Pickled Flesh Jar
Gnomish Music Box
Wooden Halfling Statuette
Runed Brass Orb
Multicolored Stone Disc
Silver Raven Emblem
Bag of 47 Teeth
Warm Obsidian Shard
Dragon Talon Necklace
Worn Socks
Unwritable Blank Book
Star-Shaped Silver Badge
Inherited Knife
Vial of Nail Clippings
Water-Activated Spark Device
Sequined White Glove
Hundred-Pocket Vest
Weightless Pebble
Goblin Sketch
Perfume-Scented Empty Vial
Gemstone Disguised as Coal
Tattered Banner Cloth
Lost Legion Rank Badge
Clapperless Silver Bell
Lamp with a Mechanical Canary
Tiny Chest on Carved Feet
Bottled Sprite Remains
Sealed Rattling Can
Orb with a Clockwork Goldfish
Silver Spoon Marked M
Gold-Colored Wooden Whistle
Hand-Sized Scarab Shell
Pair of Damaged Toy Soldiers
Button Box
Unlightable Candle
Doorless Model Cage
Weathered Key
Unsolved Treasure Map
Broken Sword Hilt
Rabbit-Foot Charm
Glass Prosthetic Eye
Grotesque Cameo
Coin-Sized Silver Skull
Alabaster Face Mask
Foul Black Incense Cone
Pleasant-Dream Nightcap
Bone Caltrop
Lensless Gold Monocle
Six-Colored Cube
Crystal Door Handle
Pink Dust Packet
Incomplete Sheet Music
Silver Earring Holding a Tear
Painted Eggshell
Folding Fan with a Cat Illustration
Musical Pipes Made of Bone
Pressed Four-Leaf Clover in an Etiquette Book
Sketch of a Machine
Ornate Ill-Fitting Scabbard
Invitation to a Fatal Party
Rat-Emblem Bronze Pentacle
Archmage's Purple Handkerchief
Incomplete Building Floor Plan
Foldaway Cloth Cap
Foreign Bank Deposit Receipt
Diary with Missing Pages
Silver Dream Snuffbox
Unidentified Iron Holy Symbol
Incomplete Hero Biography
Dragon Blood Vial
Ancient Elven Arrow
Unbendable Sewing Needle
Ornate Dwarven Brooch
Empty Red Dragon Crush Bottle
Glazed Mosaic Tile
Petrified Mouse
Dragon-Skull Pirate Flag
Secretly Moving Mechanical Crustacean or Spider
Jar of Griffon Grease
Box with a Two-Headed Worm
Urn of a Hero's Ashes""".splitlines()

ART_OBJECTS = {
    25: ("Silver Pitcher", "Bone Figurine", "Plain Gold Bracelet", "Gold-Thread Robes", "Silver-Stitched Velvet Mask",
         "Filigreed Copper Cup", "Etched Bone Dice", "Wood-Framed Hand Mirror", "Stitched Silk Kerchief", "Portrait Locket"),
    250: ("Bloodstone Gold Ring", "Ivory Figurine", "Gem-Encrusted Gold Bracelet", "Gem Pendant on a Silver Chain", "Bronze Diadem",
          "Gold-Embroidered Silk Robes", "Ten-Foot Tapestry", "Jade-Inlaid Brass Tankard", "Turquoise Animal Miniatures", "Electrum-Trimmed Gold Birdcage"),
    750: ("Moonstone Silver Cup", "Lost Funeral Music Manuscript", "Zircon-and-Ivory Wooden Harp", "Solid Gold Idol", "Dragon Comb with Garnet Eyes",
          "Amethyst Bottle Stopper", "Electrum Dragonborn Skull", "Two-Tone Precious-Metal Brooch", "Gold-Inlaid Obsidian Figurine", "Painted Gilded Battle Mask"),
    2500: ("Fire Opal on a Gold Chain", "Masterwork Antique Painting", "Moonstone-Studded Silk Mantle", "Emerald Platinum Bracelet", "Gem-Chip Embroidered Glove",
           "Gem-Set Anklet", "Gold-Case Music Box", "Four-Aquamarine Circlet", "Sapphire-and-Moonstone Eyepatch", "Pink Pearl Necklace"),
    7500: ("Gem-Encrusted Gold Crown", "Gem-Set Platinum Ring", "Ruby-Set Gold Figurine", "Emerald-Set Gold Goblet", "Platinum-Inlaid Gold Jewel Case",
           "Golden Nesting Figures", "Jade Board Game with Gold Pieces", "Jeweled Ivory Horn", "Gilded Royal Coach or Burial Barge", "Ceremonial Gold Plate with Black Pearls"),
}
TRADE_GOODS = {
    "1 CP": ("Wheat (1 lb.)",),
    "2 CP": ("Flour (2 lb.)", "Chicken"),
    "5 CP": ("Salt (1 lb.)",),
    "1 SP": ("Iron (1 lb.)", "Canvas (1 sq. yd.)"),
    "5 SP": ("Copper (1 lb.)", "Cotton Cloth (1 sq. yd.)"),
    "1 GP": ("Ginger (1 lb.)", "Goat"),
    "2 GP": ("Cinnamon (1 lb.)", "Pepper (1 lb.)", "Sheep"),
    "3 GP": ("Cloves (1 lb.)", "Pig"),
    "5 GP": ("Silver (1 lb.)", "Linen (1 sq. yd.)"),
    "10 GP": ("Silk (1 lb.)", "Cow"),
    "15 GP": ("Saffron (1 lb.)", "Ox"),
    "50 GP": ("Gold (1 lb.)",),
    "500 GP": ("Platinum (1 lb.)",),
}
SIEGE_EQUIPMENT = (
    "Ballista", "Cannon", "Flamethrower Coach", "Keg Launcher", "Lightning Cannon", "Mangonel",
    "Ram", "Siege Tower", "Suspended Cauldron", "Trebuchet",
)
DRAGON_RESISTANCES = {
    "Black": "Acid", "Blue": "Lightning", "Brass": "Fire", "Bronze": "Lightning", "Copper": "Acid",
    "Gold": "Fire", "Green": "Poison", "Red": "Fire", "Silver": "Cold", "White": "Cold",
}
GIANT_STRENGTH = {"Hill": 21, "Frost": 23, "Stone": 23, "Fire": 25, "Cloud": 27, "Storm": 29}
RESISTANCE_TYPES = ("Acid", "Cold", "Fire", "Force", "Lightning", "Necrotic", "Poison", "Psychic", "Radiant", "Thunder")
PHYSICAL_TYPES = ("Bludgeoning", "Piercing", "Slashing")
AMMUNITION = {"arrow", "bolt", "bullet", "firearm bullet", "needle", "sling bullet"}


def plain(value):
    return " ".join(html.unescape(TAGS.sub(" ", value)).split())


def canonical_url(href, base):
    target = urlsplit(urljoin(base, html.unescape(href)))
    return urlunsplit((target.scheme, target.netloc, quote(unquote(target.path), safe="/:()'"), target.query, target.fragment))


def gear_category(kind, name):
    kind = kind.casefold()
    if "poison" in kind:
        return "Poisons"
    if any(term in kind for term in ("gem", "treasure", "trade", "art object")):
        return "Gems & valuables"
    if "tool" in kind or "instrument" in kind or "gaming set" in kind:
        return "Tools"
    if "armor" in kind or "shield" in kind or name.casefold() in ARMOR:
        return "Armor"
    if "weapon" in kind or "siege" in kind:
        return "Weapons"
    return "Adventuring gear"


def ddb_equipment(folder, prefix, total_pages):
    for page in range(1, total_pages + 1):
        path = folder / f"{prefix}-equipment-{page}.html"
        text = path.read_text(encoding="utf-8-sig")
        matches = list(GEAR_ROW.finditer(text))
        if not matches or len(matches) != text.count('class="list-row-name-secondary-text"'):
            raise ValueError(f"Incomplete equipment extract from {path.name}")
        for row in matches:
            if 'id="legacy-badge"' in row["badge"]:
                continue
            name = plain(row["name"])
            kind = plain(row["type"])
            facts = [kind.rstrip(".") + "."]
            for label, value in [("Cost", row["cost"]), ("Weight", row["weight"])]:
                normalized = plain(value)
                if re.search(r"\d", normalized):
                    facts.append(f"{label}: {normalized.rstrip('.')}.")
            yield [name, gear_category(kind, name), " ".join(facts), canonical_url(row["link"], DDB)]


def ddb_magic_items(folder):
    for page in range(1, 20):
        path = folder / f"dmg-magic-{page}.html"
        text = path.read_text(encoding="utf-8-sig")
        matches = list(MAGIC_ROW.finditer(text))
        if not matches or len(matches) != text.count('<div class="row item-name">'):
            raise ValueError(f"Incomplete magic-item extract from {path.name}")
        for row in matches:
            name = plain(row["name"])
            kind = plain(row["type"])
            rarity = plain(row["rarity"])
            category = "Potions" if kind.casefold() == "potion" else "Magic items"
            details = f"{kind}. Rarity: {rarity}." if rarity else f"{kind}."
            if "i-req-attunement" in row["flags"]:
                details += " Requires attunement."
            yield [name, category, details, canonical_url(row["link"], DDB)]


def roll20_items(path, default_category):
    text = path.read_text(encoding="utf-8-sig")
    magic_start = text.find('Rules:Magic Items?expansion=33335')
    for match in CONTENTS_LINK.finditer(text):
        href, label = match.groups()
        url = canonical_url(href, ROLL20)
        parts = urlsplit(url)
        if parts.hostname != "roll20.net" or not unquote(parts.path).startswith("/compendium/dnd5e/Items:"):
            continue
        if parse_qs(parts.query).get("expansion", [""])[0] not in {"32231", "33335", "33359"}:
            continue
        slug = unquote(parts.path).split(":", 1)[1]
        name = plain(label)
        if not name or not slug or slug.endswith(".json") or name.casefold() in {"items", "here"}:
            continue
        category = default_category
        if name.casefold().startswith("potion"):
            category = "Potions"
        elif default_category == "Adventuring gear" and 0 <= magic_start < match.start():
            category = "Magic items"
        elif name.casefold() in ARMOR:
            category = "Armor"
        yield [name, category, variant_summary(name) if category == "Magic items" else "", url]


def normalized_name(name):
    name = name.casefold().replace("’", "'").strip()
    name = re.sub(r"\(\s*(\+[123])\s*\)$", r"\1", name)
    name = re.sub(r"^adamantine armor \((.+)\)$", r"adamantine \1", name)
    name = re.sub(r"^(potion|belt) of giant strength \((.+)\)$", r"\1 of \2 giant strength", name)
    return re.sub(r"\s+", " ", name)


def variant_summary(name):
    if name.endswith(" of Warning"):
        return "While attuned and within reach of the weapon, you and allies within 30 feet have Advantage on Initiative. It wakes naturally sleeping allies when combat starts."

    armor_resistance = re.search(r" of (\w+) Resistance$", name)
    if armor_resistance and armor_resistance[1] in RESISTANCE_TYPES:
        return f"Armor that grants Resistance to {armor_resistance[1]} damage while worn. Requires attunement."

    vulnerability = re.search(r" of Vulnerability \((\w+)\)$", name)
    if vulnerability and vulnerability[1] in PHYSICAL_TYPES:
        resisted = vulnerability[1]
        other = " and ".join(damage for damage in PHYSICAL_TYPES if damage != resisted)
        return f"Wearing it gives Resistance to {resisted}. Attuning curses you with Vulnerability to {other}, which persists until Remove Curse or similar magic."

    base, separator, suffix = name.partition(" of ")
    if separator and base.casefold() in AMMUNITION and suffix.endswith(" Slaying"):
        creature = suffix.removesuffix(" Slaying")
        return f"On damaging a creature of the {creature} type, deals another 6d10 Force damage, halved by a successful DC 17 Constitution save. It loses its magic after dealing the extra damage."

    bonus = re.fullmatch(r"(.+) (\+[123])", name)
    if bonus and bonus[1].casefold() in AMMUNITION:
        return f"Adds {bonus[2]} to attack and damage rolls. The ammunition loses its magic when it hits."

    if name.startswith("Adamantine ") and name.removeprefix("Adamantine ").casefold() in ARMOR:
        return "While you wear this armor, a critical hit against you becomes a normal hit."
    return ""


def reference_tables():
    art_url = DMG_RULES + "Art%20Objects?expansion=33359"
    for value, objects in ART_OBJECTS.items():
        for name in objects:
            yield [name, "Gems & valuables", f"Art object worth {value:,} GP in the 2024 treasure tables.", art_url]

    trade_url = DMG_RULES + "Trade%20Goods?expansion=33359"
    for value, goods in TRADE_GOODS.items():
        for name in goods:
            yield [name, "Gems & valuables", f"Trade good valued at {value} for the listed amount.", trade_url]

    bars_url = DMG_RULES + "Trade%20Bars?expansion=33359"
    for name, value in [("Silver Trade Bar (2 lb.)", 10), ("Silver Trade Bar (5 lb.)", 25), ("Gold Trade Bar (5 lb.)", 250)]:
        yield [name, "Gems & valuables", f"Bullion worth {value} GP per bar.", bars_url]

    siege_url = DMG_RULES + "Siege%20Equipment?expansion=33359"
    for name in SIEGE_EQUIPMENT:
        yield [name, "Siege equipment", "Siege equipment with its own in-game statistics in the 2024 Dungeon Master’s Guide.", siege_url]

    for level, (dc, bonus) in enumerate([(13, 5), (13, 5), (13, 5), (15, 7), (15, 7), (17, 9), (17, 9), (18, 10), (18, 10), (19, 11)]):
        label = f"Level {level}" if level else "Cantrip"
        name = f"Spell Scroll ({label})"
        details = f"Casts one {label.lower()} spell from your spell list and is consumed after casting. Save DC {dc}, spell attack bonus +{bonus}."
        yield [name, "Magic items", details, SRD_MAGIC_SOURCE + "#SpellScroll"]

    for color, damage in DRAGON_RESISTANCES.items():
        details = f"Scale mail that grants +1 AC, Resistance to {damage} damage, and Advantage on saves against dragon breath weapons. Requires attunement."
        yield [f"{color} Dragon Scale Mail", "Magic items", details, SRD_MAGIC_SOURCE + "#DragonScaleMail"]

    for giant, score in GIANT_STRENGTH.items():
        details = f"Raises your Strength to {score} for 1 hour if your score is lower. Drinking it has no effect if your Strength is already {score} or higher."
        yield [f"Potion of {giant} Giant Strength", "Potions", details, SRD_MAGIC_SOURCE + "#PotionofGiantStrength"]
        belt = f"Sets your Strength to {score} while worn if your normal score is lower. Requires attunement."
        yield [f"Belt of {giant} Giant Strength", "Magic items", belt, SRD_MAGIC_SOURCE + "#BeltofGiantStrength"]

    for damage in RESISTANCE_TYPES:
        yield [f"Potion of Resistance ({damage})", "Potions", f"Grants Resistance to {damage} damage for 1 hour.", SRD_MAGIC_SOURCE + "#PotionofResistance"]
        yield [f"Ring of Resistance ({damage})", "Magic items", f"While worn, grants Resistance to {damage} damage.", SRD_MAGIC_SOURCE + "#RingofResistance"]

    enspelled_source = DDB + "posts/1835-10-new-magic-items-from-the-2024-dungeon-masters"
    schools = {"Armor": "Abjuration or Illusion", "Staff": "any school of magic", "Weapon": "Conjuration, Divination, Evocation, Necromancy, or Transmutation"}
    for kind, allowed in schools.items():
        for level in range(9):
            label = f"Level {level}" if level else "Cantrip"
            attunement = "Requires attunement by a spellcaster." if kind == "Staff" else "Requires attunement."
            details = f"Holds one {label.lower()} spell of {allowed}. Spend 1 of 6 charges to cast it. Regains 1d6 charges at dawn. {attunement}"
            yield [f"Enspelled {kind} ({label})", "Magic items", details, enspelled_source]


def build(folder):
    records = {}
    for entry in [*ddb_equipment(folder, "phb", 6), *ddb_equipment(folder, "dmg", 3)]:
        records.setdefault(normalized_name(entry[0]), entry)
    print(f"D&D Beyond equipment entries: {len(records)}")
    magic_entries = list(ddb_magic_items(folder))
    for entry in magic_entries:
        records.setdefault(normalized_name(entry[0]), entry)
    print(f"D&D Beyond Dungeon Master’s Guide magic items: {len(magic_entries)}")
    references = list(roll20_items(folder / "roll-free.html", "Adventuring gear"))
    for entry in references:
        records.setdefault(normalized_name(entry[0]), entry)
    print(f"Roll20 Basic Rules: {len({normalized_name(entry[0]) for entry in references})} public item links")
    for entry in reference_tables():
        records[normalized_name(entry[0])] = entry
    if len(TRINKET_NAMES) != 100:
        raise ValueError("The Player’s Handbook trinket list must include all 100 rolls.")
    for roll, name in enumerate(TRINKET_NAMES, 1):
        label = f"{name} (Trinket {roll % 100:02d})"
        records.setdefault(normalized_name(label), [label, "Trinkets", f"Starting trinket rolled on the 2024 Player’s Handbook table ({roll % 100:02d}).", TRINKET_SOURCE])
    return sorted(records.values(), key=lambda row: normalized_name(row[0]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    result = build(args.folder)
    output = args.folder / "core-index.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Core index: {len(result)} distinct records, {dict(Counter(row[1] for row in result))}")
