"""Short equipment summaries checked against the 2024 Player's Handbook, chapter 6."""

import argparse
import json
from pathlib import Path

from index_core_books import normalized_name


ARCANE_FOCUS = "Spellcasting Focus for Sorcerers, Warlocks, and Wizards."
DRUIDIC_FOCUS = "Spellcasting Focus for Druids and Rangers."
GAMING_SET = "Uses Wisdom to spot cheating (DC 10) or win the game (DC 20). Each game has its own proficiency."
INSTRUMENT = "Uses Charisma to play a familiar tune (DC 10) or improvise one (DC 15). Bards can use it as a Spellcasting Focus."
THROWN_FLASK = "Replace one attack with a throw at a visible target within 20 ft. The Dexterity save DC is 8 + your Dexterity modifier + your Proficiency Bonus."


SUMMARIES = {
    "Acid": f"{THROWN_FLASK} A creature or object takes 2d6 Acid damage on a failed save.",
    "Alchemist's Fire": f"{THROWN_FLASK} On a failed save, a creature or object takes 1d4 Fire damage and starts burning.",
    "Antitoxin": "Drink as a Bonus Action. For 1 hour, you have Advantage on saves to avoid or end the Poisoned condition.",
    "Arcane Focus": f"{ARCANE_FOCUS} Choose a crystal, orb, rod, staff, or wand.",
    "Crystal | Orb | Rod | Wand": ARCANE_FOCUS,
    "Staff": f"{ARCANE_FOCUS} It also works as a Quarterstaff.",
    "Arrows | Arrows (20)": "A pack of 20 arrows for shortbows and longbows. A quiver can hold the whole pack.",
    "Bolts | Bolts (20)": "A pack of 20 crossbow bolts. A crossbow bolt case can hold the whole pack.",
    "Firearm Bullets | Bullets, Firearm (10)": "A pack of 10 bullets for firearms such as the pistol and musket. Store them in a pouch.",
    "Sling Bullets | Bullets, Sling (20)": "A pack of 20 bullets for slings. Store them in a pouch.",
    "Needles | Needles (50)": "A pack of 50 needles for blowguns. Store them in a pouch.",
    "Ball Bearings": "Utilize to scatter these over a level 10-ft square within 10 ft. A creature first entering it on a turn falls Prone on a failed DC 10 Dexterity save. Recovery takes 10 minutes.",
    "Caltrops": "Utilize to cover a 5-ft square within 5 ft. On first entry each turn, a failed DC 15 Dexterity save deals 1 Piercing damage and drops Speed to 0 until the creature's next turn starts. Recovery takes 10 minutes.",
    "Chain": "Utilize and pass a DC 13 Strength (Athletics) check to bind a Grappled, Incapacitated, or Restrained creature within 5 ft. Bound legs leave it Restrained. Escape with DC 18 Acrobatics or break it with DC 20 Athletics.",
    "Climber's Kit": "Utilize to anchor yourself. You can move or fall at most 25 ft from the anchor. Detach from it as a Bonus Action.",
    "Component Pouch": "Watertight storage for your spells' Material components that have no listed cost.",
    "Crossbow Bolt Case | Case, Crossbow Bolt": "Holds up to 20 crossbow bolts.",
    "Druidic Focus": f"{DRUIDIC_FOCUS} Use mistletoe, a wooden staff, or a yew wand.",
    "Sprig of Mistletoe | Druidic Focus, Sprig of Mistletoe | Yew Wand | Druidic Focus, Yew Wand": DRUIDIC_FOCUS,
    "Wooden Staff | Druidic Focus, Wooden Staff": f"{DRUIDIC_FOCUS} It also works as a Quarterstaff.",
    "Fine Clothes | Clothes, Fine": "Expensive, well-made clothing for formal occasions. Certain places and events require it for admission.",
    "Traveler's Clothes | Clothes, Traveler's": "Durable clothing made for traveling through varied environments.",
    "Glass Bottle | Bottle, Glass": "Holds up to 1½ pints of liquid.",
    "Grappling Hook": "Utilize to throw the hook at a suitable catch within 50 ft. A DC 13 Dexterity (Acrobatics) check secures it. Tie on a rope to climb.",
    "Healer's Kit": "10 uses. Utilize and spend one use to stabilize an Unconscious creature at 0 HP without a Medicine check.",
    "Holy Symbol": "Spellcasting Focus for Clerics and Paladins. Hold or wear an amulet, display an emblem on cloth or a shield, or hold a reliquary.",
    "Amulet | Holy Symbol, Amulet)": "Spellcasting Focus for Clerics and Paladins. Wear it or hold it to use it.",
    "Emblem | Holy Symbol, Emblem)": "Spellcasting Focus for Clerics and Paladins. Display it on cloth or a shield.",
    "Reliquary | Holy Symbol, Reliquary": "Spellcasting Focus for Clerics and Paladins. Hold it to use it.",
    "Holy Water": f"{THROWN_FLASK} A Fiend or Undead takes 2d8 Radiant damage on a failed save.",
    "Hunting Trap": "Utilize to set the anchored trap. A failed DC 13 Dexterity save deals 1d4 Piercing damage, drops Speed to 0 until the next turn starts, and limits movement to the chain's reach. Free a creature with DC 13 Athletics. Failure deals 1 Piercing damage.",
    "Iron Pot | Pot, Iron": "Holds up to 1 gallon.",
    "Iron Spikes | Spikes, Iron": "A bundle of 10. Utilize with a blunt tool to drive a spike into wood or earth, jam a door, or make an anchor for rope or chain.",
    "Bullseye Lantern | Lantern, Bullseye": "Burns oil to shed Bright Light in a 60-ft cone and Dim Light for 60 ft beyond that.",
    "Hooded Lantern | Lantern, Hooded": "Burns oil for 30 ft of Bright Light and another 30 ft of Dim Light. Use a Bonus Action to lower the hood to 5 ft of Dim Light or raise it again.",
    "Magnifying Glass": "Gives Advantage on checks to inspect or appraise fine detail. It can also focus sunlight onto tinder to light a fire in about 5 minutes.",
    "Manacles": "Utilize and pass DC 13 Sleight of Hand to bind a Grappled, Incapacitated, or Restrained Small or Medium target within 5 ft. Its attacks have Disadvantage. Anchor the manacles to Restrain it. Escape DC 20, break DC 25, pick lock DC 15.",
    "Map or Scroll Case | Case, Map or Scroll": "Holds up to 10 sheets of paper or 5 sheets of parchment.",
    "Net": "Replace one attack with a throw at a visible creature within 15 ft. It is Restrained on a failed Dexterity save (DC 8 + your Dex modifier + Proficiency Bonus). Huge or larger creatures succeed. Free it with DC 10 Athletics or destroy the net.",
    "Oil": "One flask fuels a lamp or lantern for 6 hours. Replace one attack to douse a target within 20 ft on a failed Dexterity save (DC 8 + your Dex modifier + Proficiency Bonus), or Utilize to coat a 5-ft square. Burning oil deals 5 Fire damage.",
    "Basic Poison | Poison, Basic": "As a Bonus Action, coat one weapon or up to three pieces of ammunition. The next hit that deals Piercing or Slashing damage adds 1d4 Poison damage. The coating expires after 1 minute.",
    "Pole": "A 10-ft pole for reaching distant objects. It grants Advantage on Athletics checks made to vault during a High or Long Jump.",
    "Portable Ram | Ram, Portable": "Adds +4 to your Strength check to break down a door. One other character can help with the ram to give you Advantage.",
    "Rope": "Utilize and pass DC 10 Sleight of Hand to tie a knot. Only Grappled, Incapacitated, or Restrained creatures can be bound unwillingly. Binding the legs Restrains. Escape with DC 15 Acrobatics or break it with DC 20 Athletics.",
    "Spell Scroll (Cantrip)": "Cast its cantrip if the spell is on your class list. Use its normal casting time with no Material components. Save DC 13, spell attack +5. The scroll is consumed when casting finishes.",
    "Spell Scroll (Level 1)": "Cast its level 1 spell if the spell is on your class list. Use its normal casting time with no Material components. Save DC 13, spell attack +5. The scroll is consumed when casting finishes.",
    "Spell Scroll": "A single-use scroll bearing one spell. You can cast it without Material components if the spell is on your class list. The spell level determines the save DC and spell attack bonus.",
    "Tinderbox": "Use a Bonus Action to light a candle, torch, or other exposed fuel. Starting a fire without exposed fuel takes 1 minute.",
    "Torch": "Burns for 1 hour with 20 ft of Bright Light and another 20 ft of Dim Light. Use it as a Simple Melee weapon to deal 1 Fire damage on a hit.",
    "Vial": "A small container that holds up to 4 ounces. It can carry potions, poisons, ink, or other liquids.",
    "Waterskin": "Holds up to 4 pints of water.",
    "Shield": "Adds +2 to Armor Class while wielded if you have shield training.",
    "Dice | Dice Set | Dragonchess | Playing Cards | Three-Dragon Ante": GAMING_SET,
    "Gaming Set, Dice | Gaming Set, Dragonchess | Gaming Set, Playing Cards | Gaming Set, Three-Dragon Ante": GAMING_SET,
    "Bagpipes | Drum | Dulcimer | Flute | Horn | Lute | Lyre | Pan Flute | Shawm | Viol": INSTRUMENT,
    "Musical Instrument, Bagpipes | Musical Instrument, Drum | Musical Instrument, Dulcimer | Musical Instrument, Flute | Musical Instrument, Horn | Musical Instrument, Lute | Musical Instrument, Lyre | Musical Instrument, Pan Flute | Musical Instrument, Shawm | Musical Instrument, Viol": INSTRUMENT,
    "Alchemist's Supplies": "Use Intelligence to identify a substance or start a fire (DC 15 each). Crafts Acid, Alchemist's Fire, Component Pouches, Oil, Paper, and Perfume.",
    "Brewer's Supplies": "Use Intelligence to identify alcohol (DC 10) or detect poison in a drink (DC 15). Can craft Antitoxin.",
    "Calligrapher's Supplies": "Use Dexterity to add decorative flourishes that protect writing against forgery (DC 15). Can craft Ink and Spell Scrolls.",
    "Carpenter's Tools": "Use Strength to seal or pry open a door or container (DC 20). Can craft wooden gear such as clubs, barrels, chests, ladders, poles, and portable rams.",
    "Cartographer's Tools": "Use Wisdom to sketch a map of a small area (DC 15). Can craft a Map.",
    "Cobbler's Tools": "Use Dexterity (DC 10) to modify shoes so their wearer has Advantage on their next Acrobatics check. Can craft a Climber's Kit.",
    "Cook's Utensils": "Use Wisdom to improve a dish (DC 10) or spot spoiled or poisoned food (DC 15). Can craft Rations.",
    "Disguise Kit": "Use Charisma to apply makeup (DC 10). Can craft a Costume.",
    "Forgery Kit": "Use Dexterity to copy up to 10 words of someone's handwriting (DC 15) or duplicate a wax seal (DC 20).",
    "Glassblower's Tools": "Use Intelligence to tell what a glass container held in the last 24 hours (DC 15). Can craft Glass Bottles, Magnifying Glasses, Spyglasses, and Vials.",
    "Herbalism Kit": "Use Intelligence to identify a plant (DC 10). Can craft Antitoxin, Candles, Healer's Kits, and Potions of Healing.",
    "Jeweler's Tools": "Use Intelligence to appraise a gemstone (DC 15). Can craft Arcane Focuses and Holy Symbols.",
    "Leatherworker's Tools": "Use Dexterity to add a design to leather (DC 10). Can craft leather and hide armor, slings, whips, parchment, and leather containers.",
    "Mason's Tools": "Use Strength to chisel a mark or hole in stone (DC 10). Can craft Block and Tackle.",
    "Navigator's Tools": "Use Wisdom to chart a course (DC 10) or work out your position from the stars (DC 15).",
    "Painter's Supplies": "Use Wisdom to make a recognizable picture of something you've seen (DC 10). Can craft Druidic Focuses and Holy Symbols.",
    "Poisoner's Kit": "Use Intelligence to tell whether something is poisoned (DC 10). Can craft Basic Poison.",
    "Potter's Tools": "Use Intelligence to tell what a ceramic object held in the last 24 hours (DC 15). Can craft Jugs and Lamps.",
    "Smith's Tools": "Use Strength to pry open a door or container (DC 20). Can craft most melee weapons, most medium armor, heavy armor, and metal gear.",
    "Thieves' Tools": "Use Dexterity to pick a lock or disarm a trap (DC 15 each).",
    "Tinker's Tools": "Use Dexterity to assemble a Tiny object from scrap (DC 20). It lasts 1 minute. Can craft pistols, muskets, locks, lanterns, and other gear.",
    "Weaver's Tools": "Use Dexterity to mend torn clothes or sew a Tiny design (DC 10 each). Can craft Padded Armor and fabric gear such as nets, tents, and rope.",
    "Woodcarver's Tools": "Use Dexterity to carve a design (DC 10). Can craft wooden weapons, bows, crossbows, some ammunition, and Arcane or Druidic Focuses.",
    "Camel": "Mount with a 450 lb carrying capacity and a listed price of 50 GP.",
    "Draft Horse": "Mount or draft animal with a 540 lb carrying capacity and a listed price of 50 GP.",
    "Elephant": "Mount with a 1,320 lb carrying capacity and a listed price of 200 GP.",
    "Mastiff": "Mount with a 195 lb carrying capacity and a listed price of 25 GP.",
    "Mule": "Mount or draft animal with a 420 lb carrying capacity and a listed price of 8 GP.",
    "Pony": "Mount with a 225 lb carrying capacity and a listed price of 30 GP.",
    "Riding Horse": "Mount with a 480 lb carrying capacity and a listed price of 75 GP.",
    "Warhorse": "Mount with a 540 lb carrying capacity and a listed price of 400 GP.",
    "Exotic Saddle | Saddle (Exotic)": "Required when riding a mount that flies or swims. Includes the tack needed to ride.",
    "Military Saddle | Saddle (Military)": "Grants Advantage on ability checks to stay mounted. Includes the tack needed to ride.",
    "Riding Saddle | Saddle (Riding)": "A standard saddle sold with the bridle, reins, bit, and other tack needed to ride.",
    "Feed per day | Feed (per day)": "A day's feed for a mount. Weighs 10 lb and costs 5 CP.",
    "Airship": "Flies at 8 mph. Crew 10, passengers 20, cargo 1 ton. AC 13, 300 HP.",
    "Galley": "Ship with a speed of 4 mph. Crew 80, cargo 150 tons. AC 15, 500 HP, damage threshold 20.",
    "Keelboat": "River or lake boat with a speed of 1 mph. Crew 1, passengers 6, cargo ½ ton. AC 15, 100 HP, damage threshold 10.",
    "Longship": "Ship with a speed of 3 mph. Crew 40, passengers 150, cargo 10 tons. AC 15, 300 HP, damage threshold 15.",
    "Rowboat": "Portable 100 lb boat for lakes and rivers. Moves at 1½ mph with 1 crew and up to 3 passengers. AC 11, 50 HP.",
    "Sailing Ship": "Ship with a speed of 2 mph. Crew 20, passengers 20, cargo 100 tons. AC 15, 300 HP, damage threshold 15.",
    "Warship": "Ship with a speed of 2½ mph. Crew 60, passengers 60, cargo 200 tons. AC 15, 500 HP, damage threshold 20.",
}


ADDITIONS = (
    ("Barding", "Armor", "Armor fitted to a mount. Use the stats of the chosen armor type. It costs four times as much and weighs twice as much as ordinary armor."),
    ("Ale (Mug)", "Adventuring gear", "A mug of ale. Listed price 4 CP."),
    ("Bread (Loaf)", "Adventuring gear", "A loaf of bread. Listed price 2 CP."),
    ("Cheese (Wedge)", "Adventuring gear", "A wedge of cheese. Listed price 1 SP."),
    ("Wine (Common)", "Adventuring gear", "A bottle of common wine. Listed price 2 SP."),
    ("Wine (Fine)", "Adventuring gear", "A bottle of fine wine. Listed price 10 GP."),
)


def apply_phb_equipment(records):
    for names, summary in SUMMARIES.items():
        for name in names.split(" | "):
            record = records.get(normalized_name(name))
            if record is not None:
                record[2] = summary

    for name, category, summary in ADDITIONS:
        record = records.setdefault(normalized_name(name), [name, category, summary])
        record[2] = summary


def write_catalog(path, catalog):
    lines = (json.dumps(entry, ensure_ascii=False) for entry in catalog)
    path.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    records = {normalized_name(entry[0]): entry for entry in catalog}
    if len(records) != len(catalog):
        parser.error("The existing catalog has duplicate normalized names.")
    apply_phb_equipment(records)
    write_catalog(args.catalog, sorted(records.values(), key=lambda entry: entry[0].casefold()))

