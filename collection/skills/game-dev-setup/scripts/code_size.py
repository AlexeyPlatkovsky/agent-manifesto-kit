"""Keep source files small and readable, without workarounds.

    python3 tools/game-dev/code_size.py [--project DIR] [--staged | --baseline]

Limits come from game-dev.json `code`. Every line counts, blank lines and comments included:
- a file over `warn_lines` prints a warning, over `max_lines` it fails;
- a line over `max_line_length` fails, also inside shader and HTML strings. Import lines and the
  URLs in a line do not count;
- consecutive comment lines stay within `comment_lines` inside code and within `doc_lines` in a
  description: a file header, a doc comment (`/**`, `///`, `##`), or a comment right above a
  function, type, member or top-level variable;
- a comment that switches off a linter, formatter or type checker states its reason, after `--` or
  in the comment line above it. `# noqa: E402` (an import after a path change) explains itself.

`--staged` checks the staged version of the staged files, for a pre-commit hook. `--baseline` records
the problems of an existing project in `baseline_file`; after that a file may not gain a problem or
make a recorded one larger. A later `--baseline` only lowers or drops entries.
"""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedev_config  # noqa: E402

SKIP_ANYWHERE = {"node_modules", "venv", "__pycache__"}
SKIP_AT_ROOT = {"dist", "build", "vendor"}
MARKER = "code_size_baseline"
KINDS = ("lines", "long_lines", "comments", "suppressions")

HASH = {".gd", ".py"}
TOKENS = {
    "hash": re.compile(r"#[^\n]*|\"\"\"|'''|\"|'"),
    "css": re.compile(r"/\*|\"|'"),
    "cs": re.compile(r"//[^\n]*|/\*|\"\"\"|(?:\$@|@\$?)\"|\"|'"),
    "slash": re.compile(r"//[^\n]*|/\*|\"|'|`|[{}]|/"),
}
QUOTED = {q: re.compile(rf"{q}(?:\\.|[^{q}\\\n])*{q}?", re.S) for q in "\"'"}
VERBATIM = re.compile(r"[$@]+\"(?:[^\"]|\"\")*\"?")
TEMPLATE = re.compile(r"(?:\\.|[^`\\$]|\$(?!\{))*", re.S)
REGEX = re.compile(r"/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/")
BEFORE_REGEX = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%<>~^]|\b(?:return|typeof|case|in|of)|^\s*(?:if|while|for)\b.*\))\s*$")

URL = re.compile(r"https?://(?:(?!\$\{)[^\s'\"`)])+")
MODULE = r"['\"][^'\"]+['\"](?:\s*with\s*\{[^}]*\})?;?\s*$"
IMPORTS = re.compile(
    rf"^\s*(?:import\s+{MODULE}|(?:import|export)\s+(?:type\s+)?[\w$*{{][\w$*{{}},\s]*\bfrom\s*{MODULE}"
    rf"|(?:\}}\s*)?from\s*{MODULE}|from\s+[\w.]+\s+import\s+[\w.,*()\s]+$|import\s+[\w.,\s]+$)")

HEADER_CODE = re.compile(r"^\s*(?:extends\b|class_name\b|@tool\b|shader_type\b|render_mode\b|#version\b|precision\b|['\"]use strict)")
MEMBER = re.compile(
    r"^\s*(?:@\w+|export\b|default\b|declare\b|abstract\b|async\b|function\b|class\b|interface\b|type\b|enum\b|namespace\b|"
    r"public\b|private\b|protected\b|internal\b|static\b|readonly\b|override\b|get\b|set\b|struct\b|"
    r"func\b|class_name\b|extends\b|signal\b|def\b)")
TOP_VARIABLE = re.compile(r"^(?:const|let|var|uniform|varying|attribute|in|out|global|instance)\b")
NOT_MEMBER = re.compile(r"^\s*(?:if|for|while|switch|catch|else|do|return|throw|await|yield|new|delete|case|using|lock|const|let|var)\b")
METHOD = re.compile(r"^\s*[\w$#<>\[\],.?\s*]*[\w$>]\s*\(.*(?:\{|\(|,)\s*\}?\s*$")
TYPED = re.compile(r"^\s*[\w<>\[\],.?]+\s+\w+\s*(?:=>|=|;|\{|\()")

TYPE_OFF = re.compile(r"@ts-(?:ignore|expect-error|nocheck)\b(.*)")
TOOL_OFF = re.compile(
    r"(?:\b(?:eslint|oxlint|stylelint)-disable(?:-next-line|-line)?\b|\bprettier-ignore\b|\bbiome-ignore\b|"
    r"\bgdlint:\s*(?:ignore|disable)\b|\bnoqa\b(?!:\s*E402\b)|\btype:\s*ignore\b|\bpylint:\s*disable\b|\bfmt:\s*(?:off|skip)\b)(.*)")


def git(root, *args):
    """Standard output of a git command in `root`, or None without git or a repository."""
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None
    return result.stdout if result.returncode == 0 else None


def wanted(name, code):
    parts = name.split("/")
    return (Path(name).suffix in code["suffixes"] and not name.startswith("tools/game-dev/")
            and (len(parts) == 1 or parts[0] not in SKIP_AT_ROOT)
            and not any(p in SKIP_ANYWHERE or p.startswith(".") for p in parts[:-1])
            and not any(fnmatch.fnmatch(name, pattern) for pattern in code["exclude"]))


def sources(root, code, staged=False):
    """Yield (relative path, text). Git decides what is ignored; without git, walk the tree."""
    if staged:
        listed = git(root, "diff", "--cached", "--name-only", "--relative", "--diff-filter=ACMR", "-z")
        if listed is None:
            raise ValueError("--staged needs git and a repository")
    else:
        listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed is None:
        names = []
        for folder, dirs, found in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_ANYWHERE and not d.startswith(".")]
            names += [(Path(folder) / n).relative_to(root).as_posix() for n in found]
    else:
        names = listed.decode("utf-8", "surrogateescape").split("\0")
    for name in sorted(n for n in set(names) if n and wanted(n, code)):
        if staged:
            data = git(root, "show", f":./{name}")
        else:
            data = (root / name).read_bytes() if (root / name).is_file() else None
        if data is not None:
            yield name, data.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")


def scan(text, suffix):
    """Split a file into code and comments: (line numbers with code, {line: comment text}, doc comment lines).

    Strings, templates and regular expressions are code, so a `#` or `//` inside them is no comment.
    """
    token = TOKENS["hash" if suffix in HASH else suffix[1:] if suffix in (".css", ".cs") else "slash"]
    code, comments, docs = set(), {}, set()
    depths = []  # open `${` of nested templates, each with its count of inner braces
    pos = line = 0
    template = False

    def take(end, into_code=True):
        nonlocal pos, line
        for offset, part in enumerate(text[pos:end].split("\n")):
            if into_code and part.strip():
                code.add(line + offset)
            elif not into_code:
                comments[line + offset] = comments.get(line + offset, "") + part
        line += text.count("\n", pos, end)
        pos = end

    while pos < len(text):
        if template:
            take(TEMPLATE.match(text, pos).end())
            if text.startswith("${", pos):
                depths.append(0)
                take(pos + 2)
            elif pos < len(text):
                take(pos + 1)
            template = False
            continue
        match = token.search(text, pos)
        if not match:
            take(len(text))
            break
        take(match.start())
        found = match.group()
        if found.startswith("//") or found.startswith("#"):
            if found.startswith(("///", "##")):
                docs.add(line)
            take(match.end(), into_code=False)
        elif found == "/*":
            if text.startswith("/**", pos) and not text.startswith("/**/", pos):
                docs.add(line)
            end = text.find("*/", pos + 2)
            take(len(text) if end < 0 else end + 2, into_code=False)
        elif "@" in found:
            take(VERBATIM.match(text, pos).end())
        elif len(found) == 3:
            end = text.find(found, pos + 3)
            take(len(text) if end < 0 else end + 3)
        elif found in QUOTED:
            take(QUOTED[found].match(text, pos).end())
        elif found == "`":
            take(pos + 1)
            template = True
        elif found == "/":
            literal = REGEX.match(text, pos) if BEFORE_REGEX.search(text[text.rfind("\n", 0, pos) + 1:pos]) else None
            take(literal.end() if literal else pos + 1)
        else:
            if depths and found == "}" and depths[-1] == 0:
                depths.pop()
                template = True
            elif depths:
                depths[-1] += 1 if found == "{" else -1
            take(pos + 1)
    return code, comments, docs


def comment_blocks(code, comments, docs):
    """Yield (first line, line after the block, lines that hold words, is a doc comment)."""
    last = -1
    for start in sorted(comments):
        if start <= last or (start in code and (start + 1 not in comments or start + 1 in code
                                                or "/*" not in comments[start] or "*/" in comments[start])):
            continue
        end = start + 1
        while end in comments and end not in code:
            end += 1
        last = end - 1
        yield start, end, sum(bool(re.search(r"\w", comments[n])) for n in range(start, end)), start in docs


def is_description(lines, code, start, end, doc):
    if doc or all(HEADER_CODE.match(lines[n]) for n in code if n < start):
        return True
    if end >= len(lines) or start in code:
        return False
    following = lines[end]
    if MEMBER.match(following) or TOP_VARIABLE.match(following):
        return True
    return not NOT_MEMBER.match(following) and bool(METHOD.match(following) or TYPED.match(following))


def length(line):
    return 0 if IMPORTS.match(line) else len(URL.sub("", line.rstrip()).expandtabs(4))


def unexplained(number, code, comments):
    text = comments[number]
    types = TYPE_OFF.search(text)
    if types:
        return not re.search(r"\w{2}", types.group(1))
    tool = TOOL_OFF.search(text)
    if not tool or re.search(r"(?:--|#)\s*\w", tool.group(1)) or re.search(r"biome-ignore[^:]*:\s*\w{2}", text):
        return False
    above = comments.get(number - 1, "")
    return number - 1 in code or not re.search(r"\w{2}", above) or bool(TOOL_OFF.search(above))


def inspect(text, suffix, code):
    """Return (line count, {kind: [(size, line number, message)]})."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    found = {kind: [] for kind in KINDS[1:]}
    limit = code["max_line_length"]
    for number, line in enumerate(lines, 1):
        if length(line) > limit:
            found["long_lines"].append((length(line), number, f"{length(line)} characters > {limit}"))
    with_code, comments, docs = scan(text, suffix)
    for number in sorted(comments):
        if unexplained(number, with_code, comments):
            found["suppressions"].append((1, number + 1, "suppression without a reason"))
    for start, end, size, doc in comment_blocks(with_code, comments, docs):
        described = is_description(lines, with_code, start, end, doc)
        limit = code["doc_lines"] if described else code["comment_lines"]
        if size > limit:
            name = "description" if described else "comment"
            found["comments"].append((size, start + 1, f"{name} of {size} lines > {limit}"))
    return len(lines), found


def measure(root, code, baseline=None, staged=False):
    """Return (problems, warnings, {file: {kind: sizes, largest first}} of everything over a limit)."""
    details, files, warnings, over = [], [], [], {}
    for name, text in sources(root, code, staged):
        total, found = inspect(text, Path(name).suffix, code)
        known = (baseline or {}).get(name, {})
        if total > code["max_lines"]:
            over.setdefault(name, {})["lines"] = [total]
            allowed = known.get("lines", [0])[0]
            if total > allowed:
                was = f"; the baseline allows {allowed}" if allowed else ""
                files.append(f"{name}: {total} lines > {code['max_lines']}{was}; split it by responsibility")
        if total > code["warn_lines"]:
            warnings.append(f"warning: {name}: {total} lines > {code['warn_lines']}")
        for kind, items in found.items():
            if not items:
                continue
            items.sort(key=lambda item: (-item[0], item[1]))
            over.setdefault(name, {})[kind] = [size for size, _, _ in items]
            allowed = known.get(kind, [])
            details += [f"{name}:{number}: {message}" for i, (size, number, message) in enumerate(items)
                        if size > (allowed[i] if i < len(allowed) else 0)]
    return details + files, warnings, over


def shrink(old, current):
    """Keep only what is still over a limit, each size at the lower of the two."""
    merged = {name: {kind: [min(pair) for pair in zip(sizes, current[name][kind])]
                     for kind, sizes in kinds.items() if kind in current[name]}
              for name, kinds in old.items() if name in current}
    return {name: kinds for name, kinds in merged.items() if kinds}


def read_baseline(path):
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    data = data.get(MARKER) if isinstance(data, dict) else None
    valid = isinstance(data, dict) and all(
        isinstance(kinds, dict) and all(k in KINDS and isinstance(v, list) and v and all(type(n) is int for n in v)
                                        for k, v in kinds.items()) for kinds in data.values())
    if not valid:
        raise ValueError(f"{path.name} is not a code size baseline: expected {MARKER}: {{file: {{{' | '.join(KINDS)}: [sizes]}}}}")
    return data


def write_baseline(path, data):
    rows = [f"    {json.dumps(name)}: {json.dumps(kinds, sort_keys=True)}" for name, kinds in sorted(data.items())]
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "{\n" + ",\n".join(rows) + "\n  }" if rows else "{}"
    path.write_text(f'{{\n  "{MARKER}": {body}\n}}\n', encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="check the staged version of the staged files")
    mode.add_argument("--baseline", action="store_true", help="record the current problems, or lower the recorded ones")
    args = parser.parse_args(argv)
    try:
        cfg, root = gamedev_config.load(args.project)
        path = root / cfg["code"]["baseline_file"]
        old = read_baseline(path)
        if args.staged:
            unstaged = git(root, "diff", "--name-only", "--", gamedev_config.CONFIG_NAME, cfg["code"]["baseline_file"])
            if unstaged:
                raise ValueError("stage or restore the limits first: " + ", ".join(unstaged.decode().split()))
        if args.baseline:
            current = measure(root, cfg["code"])[2]
            old = current if old is None else shrink(old, current)
            write_baseline(path, old)
            print(f"code_size: baseline holds {len(old)} file(s)")
        problems, warnings, _ = measure(root, cfg["code"], old, args.staged)
    except (gamedev_config.ConfigError, ValueError) as error:
        print(f"code_size: {error}", file=sys.stderr)
        return 2
    for line in warnings + problems:
        print(line)
    print(f"code_size: {len(problems)} problem(s), {len(warnings)} warning(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
