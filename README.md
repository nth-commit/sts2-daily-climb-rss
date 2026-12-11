# Slay the Spire 2 daily challenge RSS feed

`sts2_daily.py` computes the Slay the Spire 2 daily run (character, ascension, modifiers) and writes an RSS feed plus an HTML page of recent dailies. It uses only the Python standard library.

The daily logic for each game version is reverse engineered by hand and lives in its own module in `game_versions/`. The workflow publishes a feed for every version there.

## How the daily is picked (v0.107.1)

There is no daily-challenge API. The daily is derived from the UTC date alone, so the script computes it locally with no network calls:

1. Hash the date string `dd_MM_yyyy` and seed a xoshiro256** RNG with it.
2. Draw three sub-seeds: character, ascension, modifiers.
3. Character: random pick from Ironclad, Silent, Regent, Necrobinder, Defect.
4. Ascension: random integer 0 to 10.
5. Modifiers: two from the "good" list (sorted, shuffled; Draft, Sealed Deck and Insanity are mutually exclusive) and one from the "bad" list. "Character Cards" picks a character other than the daily character.

The daily resets at 00:00 UTC. The script's output matched 16 past dailies (9 Oct to 31 Oct 2026, game v0.107.1).

v0.115.0 changed the following (from the decompiled game code):

- The date string is hashed with XXH64, and the RNG keeps the full 64-bit seed.
- The three sub-seeds are raw 64-bit RNG outputs.
- The Fool is a sixth character.
- The good-modifier list is used in its listed order, without the sort and shuffle.

The v0.115.0 module matched the game's own hash and RNG code (loaded from the installed `sts2.dll`) for 400 days. It also matched the in-game daily screen for 11 Dec 2026 (game v0.115.0, Steam `public-beta` branch).

## Usage

```bash
python3 sts2_daily.py                     # today
python3 sts2_daily.py --date 2026-10-31   # a past UTC day (future dates are rejected)
python3 sts2_daily.py --json
python3 sts2_daily.py --rss feed.xml --html index.html --days 14
python3 sts2_daily.py --rss feed.xml --repost   # add a one-off copy of today's item
python3 sts2_daily.py --game-version v0.107.1   # a specific game version (default: newest)
python3 sts2_daily.py --list-versions
```

## Game versions

Each module in `game_versions/` (for example `v0_107_1.py`) holds one game version's character list, modifier lists, display text and `generate_daily`. `game_versions/rng.py` holds the RNG and date hash, which the modules share. `--game-version` picks the module. Every feed item is tagged with its version, as an RSS `<category domain="game-version">`, as a "Game version" line in the item text and on the HTML page.

Adding a version is manual, when someone asks for a feed for it:

1. Copy the newest module to a file named for the new version, for example `game_versions/v0_115_0.py`, and set `VERSION`.
2. Change the lists or logic to match the new game version.
3. Add the module to `MODULES` in `game_versions/__init__.py`.
4. Check `python3 sts2_daily.py --game-version <version> --date <day>` against the in-game daily screen for a few days.

The workflow reads the version list from `--list-versions`, so a new module gets a feed on the next run with no workflow change.

## Hosting for Slack

1. Push this folder to a GitHub repository.
2. In the repository settings, set Pages → Source to "GitHub Actions".
3. Run the "Build STS2 daily feed" workflow once by hand. After that it runs twice a day, so a run that GitHub delays or drops is covered by the other one. A matrix job builds each game version. Each version is published at `/<version>/feed.xml` and `/<version>/index.html`. The site root (`/feed.xml`, `/index.html`) serves a copy of the newest version. Each feed item links to its day on its version's page.
4. In Slack, run `/feed subscribe https://<user>.github.io/<repo>/feed.xml` in the channel (requires the Slack RSS app). That URL moves to each new version as it is added. To stay on one version, subscribe to `https://<user>.github.io/<repo>/<version>/feed.xml`. The preview Slack shows on subscribe is only visible to you; later items are posted to the whole channel.
5. To post the latest daily to the channel again, run the workflow by hand with "Repost" ticked. It adds, in every version's feed, a copy of the latest item with a one-off ID, which Slack posts on its next check. The next scheduled run drops the copy from the feed.

## Starting the workflow from a Mac

GitHub can start scheduled runs hours late. A Mac that stays on can start the workflow itself at 10:00 local time:

```bash
gh auth login                   # once, if the GitHub CLI isn't logged in
scripts/install-launchd.sh
```

This installs a launchd agent for your user. It runs while you are logged in, and a run missed during sleep happens on wake. Output goes to `~/Library/Logs/sts2-daily-climb.log`. Re-run the script after moving the repository folder. To remove the agent, run `scripts/install-launchd.sh --uninstall`.

## Maintenance

Each version module hardcodes its character list and modifier lists. Modifier summaries are paraphrased. A patch that adds a character or modifier changes the daily, so it needs a new version module (see Game versions). Item IDs (`sts2-daily-<date>`) have no version, so when the root feed moves to a new version, Slack does not post past days again.
