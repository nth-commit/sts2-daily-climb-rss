"""Daily generation for Slay the Spire 2 v0.115.0.

Worked out from the decompiled v0.115.0 game code (NDailyRunScreen.SetupLobbyParams,
ModifierModel.Pick2Good1Bad, ModelDb). Changes from v0.107.1:
- The date seed is hashed with XXH64 and the RNG keeps the full 64-bit seed.
- Sub-seeds are raw 64-bit RNG outputs.
- The Fool is a sixth character.
- The good-modifier pool is used in list order (no sort or shuffle).
"""

from __future__ import annotations

import datetime as dt

from .rng import Rng64, deterministic_hash_xxh

VERSION = "v0.115.0"

# --- Game data (order matters) ----------------------------------------------

CHARACTERS = ["IRONCLAD", "SILENT", "REGENT", "NECROBINDER", "DEFECT", "FOOL"]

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
    "NECROBINDER": "The Necrobinder", "DEFECT": "The Defect", "FOOL": "The Fool",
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
    rng = Rng64(deterministic_hash_xxh(date_str))
    char_rng = Rng64(rng.next_ulong())
    asc_rng = Rng64(rng.next_ulong())
    mod_rng = Rng64(rng.next_ulong())

    characters = [char_rng.next_item(CHARACTERS) for _ in range(players)]
    ascension = asc_rng.next_int(0, 11)

    modifiers = []
    pool = list(GOOD_MODIFIERS)
    # Character Cards never picks a character in the run. The daily screen rolls
    # once with the player as the Ironclad, then again with the daily character;
    # the second roll is the one shown.
    others = [c for c in CHARACTERS if c not in characters]
    if not others:
        pool.remove("CHARACTER_CARDS")
    for _ in range(2):
        mod = mod_rng.next_item(pool)
        if mod is None:
            raise RuntimeError("There were not enough good modifiers to fill the daily!")
        entry = {"id": mod}
        if mod == "CHARACTER_CARDS":
            entry["character"] = mod_rng.next_item(others)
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
