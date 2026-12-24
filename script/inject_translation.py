#!/usr/bin/env python3
"""Add the new translation to the built pages.

The units are the ones extract_units.py wrote, so the translation is matched to
the page by id *and* by its English text: a page whose English no longer
matches the extracted units is left alone and reported.

Per unit:

* ``split``    -- ``<span class="ci-zh2">`` right after the old ``span.ci-zh``
* ``epigraph`` -- the old Chinese paragraph gets ``class="ci-zh"`` and a new
                  ``<p class="ci-zh2">`` follows it
* ``plain``    -- the English is wrapped in ``<span class="ci-en2">`` and the
                  new Chinese follows in ``<span class="ci-zh2">``

    python3 script/inject_translation.py docs translation
"""

import html
import json
import re
import sys
from pathlib import Path

from split_lang import TOKEN, Parser
from units import balanced, from_markup, next_element, to_markup, units

ALLOWED = {"code", "strong", "em", "a", "img", "br"}
CJK = r"\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\u2018\u201d\u201c"


def clean(fragment):
    """A translation is one line; drop the spaces HTML would render between
    Chinese characters."""
    fragment = re.sub(r"\s*\n\s*", " ", fragment)
    fragment = re.sub(rf"(?<=[{CJK}])\s+(?=[{CJK}])", "", fragment)
    return fragment.strip()


def to_html(markup):
    fragment = clean(from_markup(markup))
    if not balanced(fragment):
        raise ValueError("unbalanced markup")
    for tag in re.findall(r"</?([a-zA-Z][^\s/>]*)", fragment):
        if tag.lower() not in ALLOWED:
            raise ValueError(f"tag <{tag}> is not allowed")
    return fragment


ID_ATTR = re.compile(r'\s+id\s*=\s*"[^"]*"')
ID_VALUE = re.compile(r'\sid\s*=\s*"([^"]*)"')


def relocate_ids(node, text, edits):
    """A block that had no translation keeps its anchor target inside the
    English text. In 新版中文 that text is hidden, so the id moves up to the
    block, which stays visible in every mode."""
    found = []
    for m in TOKEN.finditer(text, node.inner_start, node.inner_end):
        tok = m.group(0)
        if tok.startswith("<!") or tok.startswith("</"):
            continue
        values = ID_VALUE.findall(tok)
        if values:
            found.extend(values)
            edits.append((m.start(), m.end(), ID_ATTR.sub("", tok)))
    tag = text[node.start:node.inner_start]
    if found and not ID_VALUE.search(tag):
        edits.append((node.start, node.inner_start,
                      tag[:-1].rstrip() + ' id="%s">' % html.escape(found[0], quote=True)))


def add_class(node, text, name):
    tag = text[node.start:node.inner_start]
    if 'class="' in tag:
        return tag.replace('class="', f'class="{name} ', 1)
    return tag[:-1].rstrip() + f' class="{name}">'


def translations(out_dir, stem):
    merged = {}
    for path in sorted(out_dir.glob(f"{stem}__*.json")):
        for key, value in json.loads(path.read_text(encoding="utf-8")).items():
            if key in merged and merged[key] != value:
                raise ValueError(f"{stem}: id {key} translated twice")
            merged[key] = value
    return merged


def main():
    docs, root = Path(sys.argv[1]), Path(sys.argv[2])
    allow_missing = "--allow-missing" in sys.argv
    problems = 0

    for page in sorted(docs.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        if "ci-zh2" in text:
            continue
        units_file = root / "units" / f"{page.stem}.json"
        if not units_file.exists():
            continue
        expected = {u["id"]: u["en"] for u in
                    json.loads(units_file.read_text(encoding="utf-8"))["units"]}
        try:
            new = translations(root / "out", page.stem)
        except ValueError as error:
            print(f"{page.name}: {error}")
            problems += 1
            continue

        found = units(Parser(text).parse(), text)
        if len(found) != len(expected):
            print(f"{page.name}: {len(found)} units now, {len(expected)} "
                  f"when extracted -- skipped")
            problems += 1
            continue

        edits = []
        missing = stale = 0
        for unit in found:
            markup = to_markup(text[unit["en"].inner_start:unit["en"].inner_end])
            if expected.get(unit["id"]) != markup:
                stale += 1
                continue
            if str(unit["id"]) not in new:
                missing += 1
                continue
            try:
                html = to_html(new[str(unit["id"])])
            except ValueError as error:
                print(f"{page.name} #{unit['id']}: {error}")
                problems += 1
                continue

            if unit["kind"] == "split":
                edits.append((unit["zh"].end, unit["zh"].end,
                              f'<span class="ci-zh2">{html}</span>'))
            elif unit["kind"] == "epigraph":
                chinese = next_element(unit["node"])
                if chinese is None:
                    problems += 1
                    continue
                edits.append((chinese.start, chinese.inner_start,
                              add_class(chinese, text, "ci-zh")))
                edits.append((chinese.end, chinese.end,
                              f'<p class="ci-zh2">{html}</p>'))
            else:
                node = unit["node"]
                relocate_ids(node, text, edits)
                edits.append((node.inner_start, node.inner_start,
                              '<span class="ci-en2">'))
                edits.append((node.inner_end, node.inner_end,
                              f'</span><span class="ci-zh2">{html}</span>'))

        if stale or (missing and not allow_missing):
            print(f"{page.name}: {stale} stale, {missing} missing -- skipped")
            problems += 1
            continue
        if not edits:
            continue

        out = []
        last = 0
        for start, end, replacement in sorted(edits):
            out.append(text[last:start])
            out.append(replacement)
            last = end
        out.append(text[last:])
        page.write_text("".join(out), encoding="utf-8")
        print(f"{page.name}: {len(edits)} edits"
              + (f" ({missing} units still missing)" if missing else ""))

    print("problems:", problems)
    return 1 if problems and not allow_missing else 0


if __name__ == "__main__":
    sys.exit(main())
