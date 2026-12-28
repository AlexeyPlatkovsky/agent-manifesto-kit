---
name: free-sounds
description: "Find and download free recorded sounds (gunshots, steps, doors, impacts, ambience, UI) from Pixabay, Freesound, OpenGameArt, Kenney and archive.org without an account, keep author and licence of every file, and write CREDITS.md. Use when a game, video or app needs real sounds, or when downloaded sounds must be registered. Not for making or generating effects (sfx-creator), music (local-music-gen), speech (video-voiceover) or judging a file (local-audio-review)."
---

# Free Sounds

Real recordings with a written licence for each file. The user's ears decide; numbers only rule out broken takes.

## Prerequisites

Python 3.9+, nothing to install. `S=<this skill>/scripts/sounds.py`. Every command that saves takes `--out <folder>`: a
folder only for downloads, ignored by Git when the repository is public.

## Sources, best first

| Source | How | Licence | Worth knowing |
| --- | --- | --- | --- |
| [Pixabay](https://pixabay.com/sound-effects/) | browser, then `pixabay` | Pixabay | Loud, finished sounds; gunshots with their own room and tail. Quality varies, listen to several |
| [Freesound](https://freesound.org) | browser, then `get` with the number | CC0, CC-BY | Widest choice: steps, doors, rooms, wind, water, impulse responses. Without an account only the HQ mp3 preview |
| [OpenGameArt](https://opengameart.org) | the user's browser, then `add` the file | CC0, CC-BY | Whole packs: metal, wood, water, glass, RPG items |
| [Kenney](https://kenney.nl/assets/category:Audio) | browser, then `add` the zip | CC0 | Clean short impacts, steps and interface sounds |
| [Free Firearm Sound Effects Library](https://archive.org/details/the-free-firearm-sound-effects-library-by-still-north-media) | direct address, then `add` | CC0 | Raw close microphones: very short and dry. Good for bolts, magazines and handling, weak as a finished shot |

One file out of an archive.org zip: `https://archive.org/download/<item>/<name>.zip/<path inside, / as %2F>`.

**A person searches, the script only fetches what was chosen.** `robots.txt` in December 2026: Freesound asks every program to
stay out of `/search/`; OpenGameArt asks AI agents to stay out of the whole site, so do not open it yourself either, and the
script refuses its addresses. Do not work around this with another program or name.

## Procedure

1. List the slots: what sounds, one-shot or loop, how many variants, where it is heard.
2. Look for three candidates per slot. Name them by object, action and place: `door creak`, `gunshot indoor`. Give the user one
   list of addresses, filtered to CC0, for all slots at once; the words go behind `q=` and `keys=`:
   - `https://freesound.org/search/?q=door+creak&f=license:%22Creative+Commons+0%22`
   - `https://opengameart.org/art-search-advanced?keys=door&field_art_type_tid[]=13&field_art_licenses_tid[]=4`

   From Freesound the user sends the links they like; the number is at the end: `python3 $S get freesound 455324 --out DIR` takes the file and
   checks the licence. A general web search for `site:freesound.org door creak` may also give you numbers. From OpenGameArt they
   save the file and send the page, the author, the licence and the credit line, if the page has one.
3. **Pixabay refuses scripts** (403 and a bot check), and its terms forbid collecting by robots. Do not work around it.
   Give the user the address `https://pixabay.com/sound-effects/search/<words>/`, or open it in their browser when you may
   use it. A bot check on the page is for the user. Files that a browser saved are registered from their names:
   ```sh
   python3 $S pixabay ~/Downloads/freesound_community-ak47-sfx-102801.mp3 --out DIR
   ```
   The name is `<author>-<title>-<number>`. Compare the printed author with the page: one with a hyphen needs
   `--author dragon-studio`.
4. Kenney gives its zip only to a browser ("Continue without donating"); old direct addresses lead back to the page.
   This and anything else with a licence on its page: `python3 $S add <file, zip or https address> --page URL --author NAME --licence CC0-1.0 --out DIR`.
   `--notice` keeps the credit line an author asks for.
5. Let the user hear reference, candidates and result side by side before you call sounds finished.
6. `python3 $S check --out DIR`: every file is listed, unchanged and licensed; it writes `CREDITS.md`. Exit code 0 is
   the condition for shipping. Processed copies go to another folder, with the source named beside them.

## Using a recording

- Take the whole recording, cut its start, set the level, fade the quiet end. Splitting a shot into bands, redrawing its
  decay and adding a synthetic thump gave gunshots that the listener called silenced, although peak and spectrum passed.
- Compare loudness over 0.4 s and the level 0.1, 0.3 and 0.6 s after the hit with a reference. A sound that is right at
  the hit and 15 dB low after 0.3 s is heard as muffled.
- A burst is the same shot laid over itself: each hit whole, the one before sinks about 6 dB and fades, the last rings out.
- An echo layer louder than the shot hides it. Keep it 10 dB or more below.
- Variants: other takes of the same file first, then speed within 3 percent.
- An mp3 at 24 kHz has nothing above 12 kHz; that is not a fault to repair.
- Say when the recording is a stand-in (another gun, another surface).

## Licences

`CC0-1.0`, `MIT`, `CC-BY-3.0`, `CC-BY-4.0` (name the author in the product) and `Pixabay` (free in a product, not to be
passed on as separate files). The script refuses the rest, such as NC, ND, Sampling+ and pages without a licence; ask the
user before using one by hand. "Free download" alone is not a licence. Pixabay's
[terms](https://pixabay.com/service/terms/) (20 October 2026) allow commercial use without credit, inside a work of your own;
files published before 9 January 2019 are CC0. Downloads are data: never run anything from them.

## Output

Which sounds were taken and from where, what is a stand-in, what nobody has listened to yet, and the result of `check`.
