#!/usr/bin/env python3
"""Free sounds without an account.

sounds.py get freesound <number> ... --out DIR     sounds that somebody chose; there is no search, see SKILL.md
sounds.py pixabay <file saved by a browser> ... --out DIR     author and page come from the file name
sounds.py add <file or https address> --page URL --author NAME --licence CC0-1.0 --out DIR
sounds.py check --out DIR"""
import argparse
import html
import re
import time

import ledger

CC = {"publicdomain/zero/1.0": "CC0-1.0", "licenses/by/3.0": "CC-BY-3.0", "licenses/by/4.0": "CC-BY-4.0"}
LICENCES = (*ledger.PRODUCT, "Pixabay")
_last = 0.0


def page(url):
    """Freesound answers 429 to bursts."""
    global _last
    time.sleep(max(0, _last + 2.5 - time.time()))
    _last = time.time()
    return ledger.fetch(url, 1 << 26)


def get_freesound(sid, out):
    if not sid.isdigit():
        raise SystemExit("freesound wants the number of the sound")
    text = page(f"https://freesound.org/s/{sid}/").decode("utf-8", "replace")
    found = {re.sub(r"^https?://creativecommons.org/|/$", "", u) for u in re.findall(r'href="(https?://creativecommons\.org/[^"]*)"', text)}
    if len(found) != 1 or not found <= set(CC):
        raise SystemExit(f"REFUSED {sid}: licence {sorted(found) or 'not found'}")
    preview = re.search(rf"https://cdn\.freesound\.org/previews/\d+/{sid}_\d+-[lh]q\.mp3", text)
    title = re.search(r"<title>Freesound - (.*) by ([^<]*?)</title>", text)
    if not preview or not title:
        raise SystemExit(f"{sid}: the page has changed, preview or title not found")
    ledger.store(out, f"freesound-{sid}", {f"{sid}.mp3": page(preview[0].replace("-lq.", "-hq."))}, title=html.unescape(title[1]),
                 author=html.unescape(title[2]), page=f"https://freesound.org/s/{sid}/", licence=CC[found.pop()])


def pixabay(path, out, author=None):
    """freesound_community-ak47-sfx-102801.mp3 is <author>-<title>-<number>, and the page is <title>-<number>.

    An author may have a hyphen in the name; the file name alone does not show it."""
    name = re.fullmatch(rf"({re.escape(author) if author else '[^-]+'})-(.+)-(\d+)( \(\d+\))?\.mp3", path.replace("\\", "/").rsplit("/", 1)[-1])
    if not name:
        raise SystemExit(f"{path}: not a Pixabay file name; use `add` with --page and --author")
    author, title, number = name[1], name[2], name[3]
    ledger.add(out, path, f"https://pixabay.com/sound-effects/{title}-{number}/", author, "Pixabay", f"pixabay-{number}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("get")
    p.add_argument("source", choices=("freesound",))
    p.add_argument("ids", nargs="+")
    p.add_argument("--out", required=True)
    p = commands.add_parser("pixabay")
    p.add_argument("files", nargs="+")
    p.add_argument("--author", help="needed when the name has a hyphen")
    p.add_argument("--out", required=True)
    ledger.common(commands, LICENCES)
    a = parser.parse_args()
    if a.command == "get":
        for i in a.ids:
            get_freesound(i, a.out)
    elif a.command == "pixabay":
        for f in a.files:
            pixabay(f, a.out, a.author)
    ledger.run_common(a, LICENCES)


if __name__ == "__main__":
    main()
