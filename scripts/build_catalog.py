"""Build the local item index from Open5e SRD 2024 API JSON exports."""

import argparse
import json
import re
from pathlib import Path

from index_core_books import normalized_name
from phb_equipment import apply_phb_equipment, write_catalog


EXTRAS = [
    ("Potion of Healing", "Potions", "As a Bonus Action, drink this potion or administer it to a creature within 5 feet. The drinker regains 2d4 + 2 Hit Points."),
    ("Potion of Healing (Greater)", "Potions", "As a Bonus Action, drink this potion or administer it to a creature within 5 feet. The drinker regains 4d4 + 4 Hit Points."),
    ("Potion of Healing (Superior)", "Potions", "As a Bonus Action, drink this potion or administer it to a creature within 5 feet. The drinker regains 8d4 + 8 Hit Points."),
    ("Potion of Healing (Supreme)", "Potions", "As a Bonus Action, drink this potion or administer it to a creature within 5 feet. The drinker regains 10d4 + 20 Hit Points."),
    ("Potion of Comprehension", "Potions", "After drinking this potion, you gain the effect of Comprehend Languages for 1 hour. You understand the literal meaning of spoken languages and can read writing you touch."),
    ("Potion of Invulnerability", "Potions", "Drinking this potion gives you Resistance to all damage for 1 minute."),
    ("Potion of Invisibility", "Potions", "You become Invisible for 1 hour. The effect ends if you make an attack roll, deal damage, or cast a spell."),
    ("Potion of Poison", "Potions", "This potion mimics a beneficial potion. Drinking it deals 4d6 Poison damage and requires a DC 13 Constitution save to avoid being Poisoned for 1 hour."),
    ("Potion of Longevity", "Potions", "Reduces your physical age by 1d6 + 6 years, to a minimum of 13. Each later use adds a cumulative 10% chance to age by 1d6 + 6 years instead."),
    ("Wand of Magic Detection", "Magic items", "Spend 1 of the wand’s 3 charges to cast Detect Magic. The wand regains 1d3 expended charges daily at dawn."),
    ("Lantern of Revealing", "Magic items", "Burns for 6 hours on 1 pint of oil. Invisible creatures and objects are visible while in its 30-foot radius of Bright Light."),
    ("Diamond", "Gems & valuables", "A precious gemstone that can be traded or used as a spell component when a spell calls for a diamond of sufficient value."),
    ("Ruby", "Gems & valuables", "A red gemstone that can be traded or used as a spell component when a spell calls for a ruby of sufficient value."),
    ("Gemstones", "Gems & valuables", "Assorted gemstones can be kept as treasure or traded for their recorded value."),
]


def category_name(item, magic):
    category = item["category"]["name"]
    if category == "Potion":
        return "Potions"
    if magic or category in {"Scroll", "Wondrous Item"}:
        return "Magic items"
    if category in {"Armor", "Tools"}:
        return category
    if item.get("weapon"):
        return "Weapons"
    return "Adventuring gear"


def description(item, name, magic):
    if name == "Oil":
        return "One flask fuels a lamp or lantern for 6 hours. It can also be used to douse a creature or a 5-foot square. Burning oil deals 5 Fire damage under the applicable oil rules."

    if not magic and item.get("weapon"):
        weapon = item["weapon"]
        properties = [
            prop["property"]["name"] + (f" ({prop['detail']})" if prop.get("detail") else "")
            for prop in weapon["properties"]
        ]
        damage = weapon["damage_dice"]
        damage_type = weapon.get("damage_type")
        if damage and damage_type:
            details = f"{damage} {damage_type['name']} damage."
            if properties:
                details += f" {' · '.join(properties)}."
            return details

    if not magic and item.get("armor") and item["armor"].get("ac_display"):
        armor = item["armor"]
        details = f"Armor Class: {armor['ac_display']}."
        if armor["strength_score_required"]:
            details += f" Strength {armor['strength_score_required']} required to avoid a Speed penalty."
        if armor["grants_stealth_disadvantage"]:
            details += " Gives Disadvantage on Stealth checks."
        return details

    raw = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", item["desc"])
    raw = re.sub(r"^[#>|* -]+\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"[*_`]", "", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", raw)
    excerpt = " ".join(sentences[:2])
    if len(excerpt) > 260:
        excerpt = sentences[0]
    if len(excerpt) > 295:
        excerpt = excerpt[:292].rsplit(" ", 1)[0] + "…"
    if item.get("requires_attunement"):
        excerpt = "Requires attunement. " + excerpt
    return excerpt


def build(source):
    records = {}
    for filename, magic in [("items.json", False), ("magicitems.json", True)]:
        items = json.loads((source / filename).read_text(encoding="utf-8-sig"))
        for item in items:
            name = re.sub(r"\s*\([\d,]+\s+(?:CP|SP|GP|PP)\)$", "", item["name"]).strip()
            if name == "Potions of Healing":
                continue
            key = normalized_name(name)
            details = description(item, name, magic)
            if details:
                records.setdefault(key, [name, category_name(item, magic), details])
    for name, category, details in EXTRAS:
        records[normalized_name(name)] = [name, category, details]
    core_index = source / "dmg-index.json"
    if core_index.exists():
        for item in json.loads(core_index.read_text(encoding="utf-8-sig")):
            name = item["name"]
            key = normalized_name(name)
            category = "Potions" if item["type"].casefold() == "potion" else "Magic items"
            record = records.setdefault(key, [name, category, "", item["link"]])
            if len(record) == 3:
                record.append(item["link"])
    equipment_index = source / "core-index.json"
    if equipment_index.exists():
        for name, category, details, link in json.loads(equipment_index.read_text(encoding="utf-8-sig")):
            record = records.setdefault(normalized_name(name), [name, category, details, link])
            if details and not record[2]:
                record[2] = details
            if len(record) == 3:
                record.append(link)
    apply_phb_equipment(records)
    return sorted(records.values(), key=lambda entry: entry[0].casefold())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    catalog = build(args.source)
    write_catalog(args.target, catalog)
    print(f"Wrote {len(catalog)} catalog entries.")
