"""Check and import the game's balance data. The game always reads JSON.

    python3 tools/game-dev/balance.py check            # validate every data JSON against its schema
    python3 tools/game-dev/balance.py import [--check]  # XLSX workbooks -> data JSON (needs openpyxl)

Layout comes from game-dev.json `balance`: `data` (JSON the game loads), `schemas`
(`<name>.schema.json` for `<data>/<name>.json`), `workbooks` (XLSX sources when `source` is xlsx).

Schemas use a small JSON Schema subset: type, properties, required, additionalProperties (false),
items, enum, minimum, maximum, minLength, minItems, maxItems, uniqueItems and the extension
`uniqueKey` (an array of objects whose given key must be unique, e.g. "id").

Workbook format: one table per sheet. Row 1 holds keys, row 2 a human note (units, range), rows 3+
data. Sheets whose name starts with "_" are notes. Output per workbook: {sheet: [{key: value}]}.
Import fails on duplicate or empty keys and on duplicate or missing ids in an "id" column;
--check writes nothing and also fails when a JSON file differs from its workbook.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedev_config  # noqa: E402

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def type_ok(value, expected):
    if isinstance(expected, list):
        return any(type_ok(value, e) for e in expected)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, TYPES.get(expected, object))


def validate(value, schema, path="$"):
    """Return a list of 'path: problem' strings for the supported schema subset."""
    problems = []
    expected = schema.get("type")
    if expected is not None and not type_ok(value, expected):
        return [f"{path}: expected {expected}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            problems.append(f"{path}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            problems.append(f"{path}: {value} > maximum {schema['maximum']}")
    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        problems.append(f"{path}: shorter than {schema['minLength']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                problems.append(f"{path}: missing required key {key!r}")
        for key, item in value.items():
            if key in props:
                problems += validate(item, props[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                problems.append(f"{path}: unknown key {key!r}")
            elif isinstance(schema.get("additionalProperties"), dict):
                problems += validate(item, schema["additionalProperties"], f"{path}.{key}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            problems.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append(f"{path}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen = [json.dumps(v, sort_keys=True) for v in value]
            if len(set(seen)) != len(seen):
                problems.append(f"{path}: items are not unique")
        key = schema.get("uniqueKey")
        if key:
            ids = [v.get(key) for v in value if isinstance(v, dict)]
            dupes = sorted({str(i) for i in ids if ids.count(i) > 1})
            if dupes:
                problems.append(f"{path}: duplicate {key} {', '.join(dupes)}")
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value):
                problems += validate(item, schema["items"], f"{path}[{i}]")
    return problems


def check(cfg, root):
    data = root / cfg["balance"]["data"]
    schemas = root / cfg["balance"]["schemas"]
    problems, checked = [], 0
    files = sorted(p for p in data.rglob("*.json") if not p.is_relative_to(schemas)) if data.is_dir() else []
    # JSON generated from a workbook is checked by `import --check`; its schema is optional.
    books = root / cfg["balance"]["workbooks"]
    generated = ({p.stem for p in books.glob("*.xlsx")} if cfg["balance"]["source"] == "xlsx" and books.is_dir()
                 else set())
    for file in files:
        rel = file.relative_to(data).with_suffix("")
        schema_file = schemas / f"{rel.as_posix()}.schema.json"
        if not schema_file.is_file() and file.parent == data and file.stem in generated:
            continue
        try:
            value = json.loads(file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            problems.append(f"{file.relative_to(root)}: invalid JSON: {error}")
            continue
        if not schema_file.is_file():
            problems.append(f"{file.relative_to(root)}: no schema at {schema_file.relative_to(root)}")
            continue
        schema = json.loads(schema_file.read_text(encoding="utf-8"))
        problems += [f"{file.relative_to(root)}: {p}" for p in validate(value, schema)]
        checked += 1
    for line in problems:
        print(line)
    print(f"balance: {checked} file(s) checked, {len(problems)} problem(s)")
    return 1 if problems else 0


def read_workbook(path):
    try:
        from openpyxl import load_workbook
    except ImportError as error:
        raise SystemExit("balance: openpyxl is required for XLSX import (python3 -m pip install openpyxl)") from error
    wb = load_workbook(path, data_only=True, read_only=True)
    tables, problems = {}, []
    for ws in wb.worksheets:
        if ws.title.startswith("_"):
            continue
        rows = list(ws.iter_rows(values_only=True))
        header = list(rows[0]) if rows else []
        while header and header[-1] is None:
            header.pop()
        if None in header:
            problems.append(f"{ws.title}: empty key in row 1")
        keys = [k for k in header if k is not None]
        if len(set(keys)) != len(keys):
            problems.append(f"{ws.title}: duplicate column keys")
        data = [dict(zip(keys, r)) for r in rows[2:] if any(v is not None for v in r[:len(keys)])]
        if "id" in keys:
            ids = [d.get("id") for d in data]
            if None in ids:
                problems.append(f"{ws.title}: row without id")
            if len(set(i for i in ids if i is not None)) != len([i for i in ids if i is not None]):
                problems.append(f"{ws.title}: duplicate ids")
        tables[ws.title] = data
    return tables, problems


def import_workbooks(cfg, root, only_check):
    src = root / cfg["balance"]["workbooks"]
    out_dir = root / cfg["balance"]["data"]
    failed = False
    books = sorted(p for p in src.glob("*.xlsx") if not p.name.startswith("~$")) if src.is_dir() else []
    if not books:
        print(f"balance: no workbooks in {src.relative_to(root)} (balance.source is xlsx)")
        return 1
    for book in books:
        tables, problems = read_workbook(book)
        for p in problems:
            print(f"{book.name}: {p}")
        failed |= bool(problems)
        out = out_dir / f"{book.stem}.json"
        text = json.dumps(tables, indent=1, ensure_ascii=False, default=str) + "\n"
        if problems:
            continue
        if only_check:
            current = out.read_text(encoding="utf-8") if out.is_file() else None
            if current != text:
                print(f"{book.name}: {out.relative_to(root)} is out of date; run balance.py import")
                failed = True
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            print(f"{book.name} -> {out.relative_to(root)} ({', '.join(f'{k}:{len(v)}' for k, v in tables.items())})")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    imp = sub.add_parser("import")
    imp.add_argument("--check", action="store_true", help="validate only; fail on drift")
    args = parser.parse_args(argv)
    try:
        cfg, root = gamedev_config.load(args.project)
    except gamedev_config.ConfigError as error:
        print(f"balance: {error}", file=sys.stderr)
        return 2
    if args.command == "check":
        return check(cfg, root)
    return import_workbooks(cfg, root, args.check)


if __name__ == "__main__":
    sys.exit(main())
