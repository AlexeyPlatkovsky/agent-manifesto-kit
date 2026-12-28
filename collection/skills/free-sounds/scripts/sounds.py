#!/usr/bin/env python3
"""Free sounds without an account.

sounds.py search freesound|opengameart "words" [--by]     --by: also sounds that ask for credit (CC-BY)
sounds.py get freesound <id> | opengameart <page name>  --out DIR
sounds.py pixabay <file saved by a browser> ... --out DIR     author and page come from the file name
sounds.py add <file or https address> --page URL --author NAME --licence CC0-1.0 --out DIR
sounds.py check --out DIR"""
import argparse
import html
import re
import time
import urllib.parse

import ledger

AUDIO = (".wav", ".ogg", ".mp3", ".flac", ".aif", ".aiff")
CC = {"publicdomain/zero/1.0": "CC0-1.0", "licenses/by/3.0": "CC-BY-3.0", "licenses/by/4.0": "CC-BY-4.0"}
OGA = {"CC0": "CC0-1.0", "CC-BY 3.0": "CC-BY-3.0", "CC-BY 4.0": "CC-BY-4.0"}
LICENCES = (*ledger.PRODUCT, "Pixabay")
_last = 0.0


def page(url):
    """Freesound answers 429 to bursts; the robots.txt of OpenGameArt asks for 10 seconds between requests."""
    global _last
    pause = 10 if urllib.parse.urlsplit(url).hostname == "opengameart.org" else 2.5
    time.sleep(max(0, _last + pause - time.time()))
    _last = time.time()
    return ledger.fetch(url, 1 << 26)


def search_freesound(words, by):
    kinds = ['"Creative Commons 0"'] + (['"Attribution"'] if by else [])
    query = urllib.parse.urlencode({"q": words, "f": f"license:({' OR '.join(kinds)})" if by else f"license:{kinds[0]}"})
    text = page("https://freesound.org/search/?" + query).decode("utf-8", "replace")
    for block in text.split('class="bw-player"')[1:16]:
        def field(key):
            found = re.search(f'data-{key}="([^"]*)"', block)
            return html.unescape(found[1]) if found else ""
        yield (f"{field('sound-id'):>8} {float(field('duration') or 0):6.1f} s  {field('num-downloads'):>6} downloads  "
               f"{field('username')}: {field('title')[:70]}")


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


def search_opengameart(words, by):
    query = [("keys", words), ("field_art_type_tid[]", 13), ("field_art_licenses_tid[]", 4), ("sort_by", "count"), ("sort_order", "DESC")]
    if by:
        query += [("field_art_licenses_tid[]", 2), ("field_art_licenses_tid[]", 17981)]
    text = page("https://opengameart.org/art-search-advanced?" + urllib.parse.urlencode(query)).decode("utf-8", "replace")
    seen = {}
    for name, title in re.findall(r'<a href="/content/([^"#?]+)"[^>]*>([^<]+)</a>', text):
        if name != "faq":
            seen.setdefault(name, html.unescape(title))
    for name, title in list(seen.items())[:20]:
        yield f"{name}  ({title})"


def credit_line(text):
    """The site uses both labels; a page may carry each of them."""
    found = re.findall(r'Attribution (?:Notice|Instructions).*?field-items">(.*?)</div></div>', text, re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", " ".join(dict.fromkeys(found)))).split())


def get_opengameart(name, out):
    if not re.fullmatch(r"[\w.-]+", name):
        raise SystemExit("opengameart wants the last part of the page address")
    address = f"https://opengameart.org/content/{name}"
    text = page(address).decode("utf-8", "replace")
    names = {html.unescape(n).strip() for n in re.findall(r"class=['\"]license-name['\"]>([^<]*)<", text)}
    allowed = [OGA[n] for n in OGA if n in names]     # several licences on a page mean a choice
    if not allowed:
        raise SystemExit(f"REFUSED {name}: licence {sorted(names) or 'not found'}")
    title, author = re.search(r"<title>(.*?)(?: \| OpenGameArt.org)?</title>", text, re.S), re.search(r'field-name-author-submitter.*?<a href="/users/[^>]*>([^<]*)<', text, re.S)
    block = text[text.find("field-name-field-art-files"):]
    files = {}
    for url in dict.fromkeys(re.findall(r'href="(https://opengameart\.org/sites/default/files/[^"]+)"', block)):
        url = html.unescape(url)
        base = urllib.parse.unquote(url.rsplit("/", 1)[1])
        if base.lower().endswith(".zip"):
            files.update({f"{base[:-4]}/{n}": b for n, b in ledger.unzip(page(url), AUDIO).items()})
        elif base.lower().endswith(AUDIO):
            files[base] = page(url)
        else:
            print(f"SKIPPED {base}: open the page and unpack it by hand")
    if not files or not author:
        raise SystemExit(f"{name}: nothing to take (author {'found' if author else 'not found'})")
    notice = credit_line(text)
    ledger.store(out, name, files, title=html.unescape(title[1]).strip() if title else name, author=html.unescape(author[1]), page=address, licence=allowed[0], notice=notice)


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
    p = commands.add_parser("search")
    p.add_argument("source", choices=("freesound", "opengameart"))
    p.add_argument("words")
    p.add_argument("--by", action="store_true")
    p = commands.add_parser("get")
    p.add_argument("source", choices=("freesound", "opengameart"))
    p.add_argument("ids", nargs="+")
    p.add_argument("--out", required=True)
    p = commands.add_parser("pixabay")
    p.add_argument("files", nargs="+")
    p.add_argument("--author", help="needed when the name has a hyphen")
    p.add_argument("--out", required=True)
    ledger.common(commands, LICENCES)
    a = parser.parse_args()
    if a.command == "search":
        lines = list(globals()[f"search_{a.source}"](a.words, a.by))
        print("\n".join(lines) or "nothing found")
    elif a.command == "get":
        for i in a.ids:
            globals()[f"get_{a.source}"](i, a.out)
    elif a.command == "pixabay":
        for f in a.files:
            pixabay(f, a.out, a.author)
    ledger.run_common(a, LICENCES)


if __name__ == "__main__":
    main()
