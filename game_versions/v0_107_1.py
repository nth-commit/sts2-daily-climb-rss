"""Daily generation for Slay the Spire 2 v0.107.1.

Output matched 16 in-game dailies from 9 Oct to 31 Oct 2026.
"""

from __future__ import annotations

import datetime as dt

from .rng import M32, Rng, deterministic_hash

VERSION = "v0.107.1"

# --- Game data (order matters) ----------------------------------------------

CHARACTERS = ["IRONCLAD", "SILENT", "REGENT", "NECROBINDER", "DEFECT"]

GOOD_MODIFIERS = [
    "DRAFT", "SEALED_DECK", "HOARDER", "SPECIALIZED", "INSANITY",
    "ALL_STAR", "FLIGHT", "VINTAGE", "CHARACTER_CARDS",
]
BAD_MODIFIERS = [
    "DEADLY_EVENTS", "CURSED_RUN", "BIG_GAME_HUNTER", "MIDAS",
    "MURDEROUS", "NIGHT_TERRORS", "TERMINAL",
]
MUTUALLY_EXCLUSIVE = [{"SEALED_DECK", "DRAFT", "INSANITY"}]

# --- Display text (names from the game, summaries paraphrased) --------------

CHARACTER_NAMES = {
    "IRONCLAD": "The Ironclad", "SILENT": "The Silent", "REGENT": "The Regent",
    "NECROBINDER": "The Necrobinder", "DEFECT": "The Defect",
}
MODIFIER_TEXT = {
    "ALL_STAR": ("All Star", "Your starting deck includes 5 colorless cards."),
    "BIG_GAME_HUNTER": ("Big Game Hunter", "More Elites appear, and they give better rewards."),
    "CURSED_RUN": ("Cursed Run", "Gain a random Curse at the start of every Act."),
    "DEADLY_EVENTS": ("Deadly Events", "Unknown rooms may hold Elites, but Treasure is also more common there."),
    "DRAFT": ("Draft", "Build your starting deck by picking from 10 card rewards."),
    "FLIGHT": ("Flight", "Travel to any room on the next floor, regardless of paths."),
    "HOARDER": ("Hoarder", "Every card you add comes with 2 extra copies. The Merchant won't remove cards."),
    "INSANITY": ("Insanity", "Your starting deck is 30 random cards."),
    "MIDAS": ("Midas", "Enemies give triple gold, but you can't upgrade cards at Rest Sites."),
    "MURDEROUS": ("Murderous", "You and every enemy start each combat with 3 Strength."),
    "NIGHT_TERRORS": ("Night Terrors", "Resting fully heals you but lowers your Max HP by 5."),
    "SEALED_DECK": ("Sealed Deck", "Pick 10 of 30 cards to form your starting deck."),
    "SPECIALIZED": ("Specialized", "Your starting deck includes 5 copies of one card."),
    "TERMINAL": ("Terminal", "Lose 1 Max HP on entering each room. Start every combat with 5 Plating."),
    "VINTAGE": ("Vintage", "Normal fights reward relics in place of cards."),
}
ASCENSION_TITLES = [
    "No Ascension", "Swarming Elites", "Weary Traveler", "Poverty", "Tight Belt",
    "Ascender's Bane", "Inflation", "Scarcity", "Tough Enemies", "Deadly Enemies", "Double Boss",
]


def generate_daily(date: dt.date, players: int = 1) -> dict:
    date_str = date.strftime("%d_%m_%Y")
    rng = Rng(deterministic_hash(date_str) & M32)
    char_rng = Rng(rng.next_uint())
    asc_rng = Rng(rng.next_uint())
    mod_rng = Rng(rng.next_uint())

    characters = [char_rng.next_item(CHARACTERS) for _ in range(players)]
    ascension = asc_rng.next_int(0, 11)

    modifiers = []
    # The good-modifier pool is sorted by ID before it is shuffled.
    pool = mod_rng.shuffle(sorted(GOOD_MODIFIERS))
    for _ in range(2):
        mod = mod_rng.next_item(pool)
        if mod is None:
            raise RuntimeError("There were not enough good modifiers to fill the daily!")
        entry = {"id": mod}
        if mod == "CHARACTER_CARDS":
            # Character Cards never picks the daily character.
            entry["character"] = mod_rng.next_item([c for c in CHARACTERS if c not in characters])
        modifiers.append(entry)
        pool.remove(mod)
        for group in MUTUALLY_EXCLUSIVE:
            if mod in group:
                pool = [m for m in pool if m not in group]
    modifiers.append({"id": mod_rng.next_item(BAD_MODIFIERS)})

    return {
        "date": date.isoformat(),
        "seed": f"{date_str}_{players}P",
        "character": characters[0],
        "characters": characters,
        "ascension": ascension,
        "modifiers": modifiers,
    }


def describe_modifier(m: dict) -> tuple[str, str]:
    if m["id"] == "CHARACTER_CARDS":
        name = m["character"].title()
        return f"{name} Cards", f"{name} cards can show up in rewards and shops."
    return MODIFIER_TEXT.get(m["id"], (m["id"].replace("_", " ").title(), ""))
