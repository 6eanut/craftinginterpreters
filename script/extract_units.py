#!/usr/bin/env python3
"""Write the English blocks of every page that still need a Chinese
translation to translation/units/<page>.json.

    python3 script/extract_units.py docs translation/units
"""

import json
import sys
from pathlib import Path

from split_lang import Parser
from units import to_markup, units


def main():
    docs, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    words = 0
    for page in sorted(docs.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        items = []
        for unit in units(Parser(text).parse(), text):
            english = text[unit["en"].inner_start:unit["en"].inner_end]
            markup = to_markup(english)
            items.append({"id": unit["id"], "kind": unit["kind"], "en": markup})
            words += len(markup.split())
        (out / f"{page.stem}.json").write_text(
            json.dumps({"page": page.name, "units": items},
                       ensure_ascii=False, indent=1),
            encoding="utf-8")
        total += len(items)
        print(f"{page.name:36s} {len(items):5d} units")
    print(f"\n{total} units, about {words} words")


if __name__ == "__main__":
    sys.exit(main())
