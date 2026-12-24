#!/usr/bin/env python3
"""Wrap the English and the Chinese half of every bilingual block of the built
site in <span class="ci-en"> / <span class="ci-zh">.

The upstream translation puts the Chinese text right after the English text in
the same markdown paragraph, so the built HTML carries no markup that separates
the two languages. This script finds the boundary -- the start of the source
line that holds the first CJK character of a block -- and inserts the two spans
without touching any other byte of the page. Inline elements that straddle the
boundary (a link or <strong> opened in the English half and closed in the
Chinese half) are closed and reopened so the result stays well-formed.

Run it again after every rebuild of docs/; it is idempotent, because a page that
already contains the markers is left alone.

    python3 script/split_lang.py docs [--report report.json]
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

# CJK ideographs, CJK punctuation and full-width forms. Curly quotes and dashes
# are deliberately excluded: the English text uses them too.
CJK = re.compile(
    "[\u2e80-\u2fff\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff"
    "\uf900-\ufaff\ufe30-\ufe4f\uff00-\uffef]"
)

LATIN_WORD = re.compile(r"[A-Za-z]{2,}")
LATIN_RUN = re.compile(r"[A-Za-z][A-Za-z ,.;:'\"()\-]{60,}")
ID = re.compile(r"\sid\s*=", re.I)
ID_ATTR = re.compile(r"\s+id\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}

# Elements whose text counts as one translatable block.
BLOCKS = {
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "td", "th", "dt", "dd",
    "figcaption", "caption", "blockquote", "div", "cite",
}

# A block that contains one of these is a container or code: skip it and visit
# its children instead.
NESTED = BLOCKS | {
    "ul", "ol", "dl", "table", "thead", "tbody", "tr", "aside", "figure",
    "section", "article", "nav", "pre", "form",
}

TOKEN = re.compile(
    r"<!--.*?-->|<!DOCTYPE[^>]*>|</?[a-zA-Z][^\s/>]*(?:\"[^\"]*\"|'[^']*'|[^>\"'])*>",
    re.S,
)

NAME = re.compile(r"</?([a-zA-Z][^\s/>]*)")

MARK_EN = '<span class="ci-en">'
MARK_ZH = '<span class="ci-zh">'


class Node:
    __slots__ = ("kind", "name", "start", "inner_start", "inner_end", "end",
                 "children", "parent")


class Parser:
    """Just enough HTML to find element boundaries; nothing is rewritten."""

    def __init__(self, text):
        self.text = text
        self.root = Node()
        self.root.kind = "root"
        self.root.children = []
        self.tags = []  # (start, end) of every tag and comment

    def parse(self):
        text = self.text
        stack = [self.root]
        pos = 0
        for m in TOKEN.finditer(text):
            if m.start() > pos:
                self._add(stack[-1], "text", pos, m.start())
            pos = m.end()
            tok = m.group(0)
            self.tags.append((m.start(), m.end()))
            if tok.startswith("<!"):
                self._add(stack[-1], "comment", m.start(), m.end())
                continue
            name = NAME.match(tok).group(1).lower()
            if tok.startswith("</"):
                for i in range(len(stack) - 1, 0, -1):
                    if stack[i].name == name:
                        while len(stack) > i:
                            node = stack.pop()
                            node.inner_end = m.start()
                            node.end = m.end()
                        break
                continue
            node = self._add(stack[-1], "element", m.start(), m.end())
            node.name = name
            node.inner_start = m.end()
            node.inner_end = len(text)
            node.end = len(text)
            if name not in VOID and not tok.endswith("/>"):
                stack.append(node)
        if pos < len(text):
            self._add(stack[-1], "text", pos, len(text))
        return self.root

    @staticmethod
    def _add(parent, kind, start, end):
        node = Node()
        node.kind = kind
        node.start, node.end = start, end
        node.children = []
        node.parent = parent
        parent.children.append(node)
        return node


def descendants(node):
    for child in node.children:
        if child.kind == "element":
            yield child
            yield from descendants(child)


def text_nodes(node):
    for child in node.children:
        if child.kind == "text":
            yield child
        elif child.kind == "element":
            yield from text_nodes(child)


def visible(fragment):
    """The text a reader sees: tags dropped, entities decoded."""
    return html.unescape(re.sub(r"<[^>]*>", " ", fragment))


def open_elements(fragment):
    """(name, raw open tag, offset) of every element still open at the end of
    the fragment, outermost first; None when a stray end tag shows up."""
    stack = []
    for m in TOKEN.finditer(fragment):
        tok = m.group(0)
        if tok.startswith("<!"):
            continue
        name = NAME.match(tok).group(1).lower()
        if tok.startswith("</"):
            if not stack or stack[-1][0] != name:
                return None
            stack.pop()
        elif name not in VOID and not tok.endswith("/>"):
            stack.append((name, tok, m.start()))
    return stack


def blocks(node, in_pre=False):
    """Yield leaf blocks, outermost first, skipping anything inside <pre>."""
    for child in node.children:
        if child.kind != "element":
            continue
        pre = in_pre or child.name == "pre"
        if not pre and child.name in BLOCKS:
            if not any(d.name in NESTED for d in descendants(child)):
                yield child
        yield from blocks(child, pre)


def has_cjk(node, text):
    return any(CJK.search(text[t.start:t.end]) for t in text_nodes(node))


def epigraph_edits(root, text):
    """Chapter epigraphs keep the English quotation and its translation in two
    paragraphs. Mark the English one, so that it hides together with the
    English half of a bilingual paragraph."""
    edits = []
    for quote in (n for n in descendants(root) if n.name == "blockquote"):
        kids = [c for c in quote.children
                if c.kind == "element" and c.name in ("p", "div")]
        for kid, nxt in zip(kids, kids[1:]):
            if has_cjk(kid, text) or not has_cjk(nxt, text):
                continue
            tag = text[kid.start:kid.inner_start]
            if "ci-en" in tag:
                continue
            if 'class="' in tag:
                new = tag.replace('class="', 'class="ci-en ', 1)
            else:
                new = tag[:-1].rstrip() + ' class="ci-en">'
            edits.append((kid.start, kid.inner_start, new))
    return edits


def split_page(path, report, patch=False):
    text = path.read_text(encoding="utf-8")
    if not patch and (MARK_EN in text or "ci-en" in text):
        return "skipped"

    parser = Parser(text)
    root = parser.parse()
    edits = []  # (start, end, replacement); start == end means an insertion
    for node in blocks(root):
        if patch and "ci-en" in text[node.inner_start:node.inner_end]:
            continue  # this block is already split
        owner = first = None
        for tnode in text_nodes(node):
            m = CJK.search(text[tnode.start:tnode.end])
            if m:
                owner, first = tnode, tnode.start + m.start()
                break
        if first is None:
            continue  # English only: left visible on purpose.

        newline = text.rfind("\n", node.inner_start, first)
        if newline < node.inner_start:
            # No line break before the Chinese: a Chinese-only block (table of
            # contents, chapter title) unless the English is real.
            before = visible(text[node.inner_start:first])
            words = LATIN_WORD.findall(before)
            sentence = re.search(r"[A-Za-z][.!?][\"'”’)]*\s*$", before)
            if len(words) < 3 and not (len(words) >= 2 and sentence):
                continue
            space = text.rfind(" ", node.inner_start, first)
            between = text[space + 1:first].strip() if space >= 0 else ""
            # The Chinese half may open with a Latin word ("this 的无效使用"),
            # but only when the English half is long enough to be sure.
            leading = re.fullmatch(r"[A-Za-z][A-Za-z0-9_().\-]{0,15}", between)
            if (space < node.inner_start
                    or (between and not (len(words) >= 3 and leading))
                    or any(s <= space < e for s, e in parser.tags)):
                report["no_line_break"].append(
                    {"page": path.name,
                     "text": text[node.inner_start:node.inner_end][:200]})
                continue
            boundary = space + 1
        else:
            boundary = newline + 1
            if any(s <= boundary < e for s, e in parser.tags):
                boundary = owner.start  # the newline sits inside a tag
        if boundary <= node.inner_start:
            continue  # Chinese only.

        english = text[node.inner_start:boundary]
        chinese = text[boundary:node.inner_end]
        if CJK.search(visible(english)):
            report["english_with_cjk"].append(
                {"page": path.name, "text": english.strip()[:200]})
            continue
        if not english.strip() or not CJK.search(chinese):
            continue
        opened = open_elements(english)
        if opened is None:
            report["stray_end_tag"].append(
                {"page": path.name, "text": english[-200:]})
            continue
        # An element that carries the anchor target of a heading is closed and
        # reopened at the boundary. The id goes to the Chinese half: that half
        # stays visible in "仅中文", and a hidden target cannot be scrolled to.
        for name, raw, offset in opened:
            if ID.search(raw):
                start = node.inner_start + offset
                edits.append((start, start + len(raw), ID_ATTR.sub("", raw)))
        if LATIN_RUN.search(visible(chinese)):
            report["chinese_with_english"].append(
                {"page": path.name, "text": chinese.strip()[:200]})

        closing = "".join(f"</{name}>" for name, _, _ in reversed(opened))
        reopening = "".join(raw for _, raw, _ in opened)
        edits.append((node.inner_start, node.inner_start, MARK_EN))
        edits.append((boundary, boundary,
                      closing + "</span>" + MARK_ZH + reopening))
        edits.append((node.inner_end, node.inner_end, "</span>"))

    edits.extend(epigraph_edits(root, text))

    if not edits:
        return "clean"

    out = []
    last = 0
    for start, end, replacement in sorted(edits):
        out.append(text[last:start])
        out.append(replacement)
        last = end
    out.append(text[last:])
    path.write_text("".join(out), encoding="utf-8")
    return "split"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docs", type=Path)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--patch", action="store_true",
                    help="also visit pages that are already split, and split "
                         "the blocks that were left alone earlier")
    args = ap.parse_args()

    report = {key: [] for key in (
        "no_line_break", "english_with_cjk", "stray_end_tag",
        "chinese_with_english")}
    counts = {}
    for page in sorted(args.docs.glob("*.html")):
        result = split_page(page, report, args.patch)
        counts[result] = counts.get(result, 0) + 1
    print(counts)
    for key, items in report.items():
        print(f"{key}: {len(items)}")
        for item in items[:12]:
            print("   ", item["page"], "|",
                  item["text"].replace("\n", " ")[:150])
    if args.report:
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
