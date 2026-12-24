#!/usr/bin/env python3
"""Translation units: the English blocks of a built page that need a Chinese
translation, and the little markup the translators write.

Three kinds of unit, in document order:

* ``split``     -- the English half (``span.ci-en``) of a block that already
                   has an old Chinese half (``span.ci-zh``);
* ``epigraph``  -- the English quotation paragraph (``p.ci-en``) that opens a
                   chapter, whose Chinese is the paragraph after it;
* ``plain``     -- a block that is still English only.

Code blocks, their captions, the navigation, the footer and attribution lines
are never units: the code and its comments stay as the author wrote them.
"""

import html
import re

from split_lang import (BLOCKS, CJK, NESTED, NAME, TOKEN, VOID, descendants,
                        text_nodes)

SKIP_TAGS = {"nav", "footer", "pre", "script", "style", "cite"}
SKIP_CLASSES = {"codehilite", "source-file", "source-file-narrow", "prev-next",
                "sign-up", "scrim"}

LATIN = re.compile(r"[A-Za-z]{2,}")


def classes(node, text):
    tag = text[node.start:node.inner_start]
    m = re.search(r'class\s*=\s*"([^"]*)"', tag)
    return set(m.group(1).split()) if m else set()


def is_leaf(node):
    return not any(d.name in NESTED for d in descendants(node))


def candidates(node, text, skipped=False):
    """Leaf blocks in document order, minus everything inside a skipped
    element (navigation, code, captions, footer, attribution)."""
    for child in node.children:
        if child.kind != "element":
            continue
        skip = skipped or child.name in SKIP_TAGS or (classes(child, text) & SKIP_CLASSES)
        if not skip and child.name in BLOCKS and is_leaf(child):
            yield child
        yield from candidates(child, text, skip)


def child_span(node, text, name):
    for child in node.children:
        if child.kind != "element" or child.name != "span":
            continue
        if name in classes(child, text):
            return child
    return None


def next_element(node):
    siblings = node.parent.children
    index = siblings.index(node)
    for sibling in siblings[index + 1:]:
        if sibling.kind == "element":
            return sibling
    return None


def plain_text(node, text):
    return re.sub(r"\s+", " ", html.unescape(
        "".join(text[t.start:t.end] for t in text_nodes(node)))).strip()


def units(root, text):
    """Every block that needs a translation, with a stable id per page."""
    out = []
    for node in candidates(root, text):
        if node.name == "p" and "ci-en" in classes(node, text):
            out.append({"kind": "epigraph", "node": node,
                        "en": node, "zh": None})
            continue
        english = child_span(node, text, "ci-en")
        chinese = child_span(node, text, "ci-zh")
        if english is not None and chinese is not None:
            out.append({"kind": "split", "node": node, "en": english,
                        "zh": chinese})
            continue
        body = plain_text(node, text)
        if not CJK.search(body) and LATIN.search(body):
            out.append({"kind": "plain", "node": node, "en": node, "zh": None})
    for index, unit in enumerate(out, 1):
        unit["id"] = index
    return out


# --- the markup the translators read and write -------------------------------

ESCAPE = {"\\": "\\\\", "`": "\\`", "*": "\\*", "[": "\\[", "]": "\\]"}


def to_markup(fragment):
    """Inline HTML -> `` `code` ``, ``**bold**``, ``*italic*``, ``[t](u)``.
    Images and line breaks are kept as raw tags; other tags are dropped."""
    out = []
    stack = []  # (name, what to write when the matching close tag shows up)
    in_code = 0
    pos = 0
    for m in TOKEN.finditer(fragment):
        if m.start() > pos:
            chunk = fragment[pos:m.start()]
            out.append(html.unescape(chunk) if in_code else escape_plain(chunk))
        pos = m.end()
        tok = m.group(0)
        if tok.startswith("<!"):
            continue
        name = NAME.match(tok).group(1).lower()
        if tok.startswith("</"):
            if stack and stack[-1][0] == name:
                out.append(stack.pop()[1])
                if name == "code":
                    in_code -= 1
            continue
        if name in ("img", "br"):
            out.append(tok)
        elif name == "code":
            out.append("`")
            stack.append(("code", "`"))
            in_code += 1
        elif name in ("strong", "b"):
            out.append("**")
            stack.append((name, "**"))
        elif name in ("em", "i"):
            out.append("*")
            stack.append((name, "*"))
        elif name == "a":
            href = re.search(r'href\s*=\s*"([^"]*)"', tok)
            out.append("[")
            stack.append(("a", "](%s)" % (href.group(1) if href else "")))
        else:
            stack.append((name, ""))
    if pos < len(fragment):
        chunk = fragment[pos:]
        out.append(html.unescape(chunk) if in_code else escape_plain(chunk))
    return re.sub(r"[ \t]+", " ", "".join(out)).strip()


def escape_plain(chunk):
    return "".join(ESCAPE.get(c, c) for c in html.unescape(chunk))


RAW = re.compile(r"<(?:img|br)\b[^>]*>", re.I)
CODE = re.compile(r"\\?(.)", re.S)


def from_markup(markup):
    """The inverse: lightweight markup -> inline HTML."""
    raw = []

    def stash(m):
        raw.append(m.group(0))
        return "\x00%d\x00" % (len(raw) - 1)

    text = RAW.sub(stash, markup)
    out = []
    pos = 0
    pattern = re.compile(r"\\([\\`*\[\]])|`([^`]*)`|\*\*(.+?)\*\*|"
                         r"(?<!\*)\*([^*]+)\*(?!\*)|\[([^\]]*)\]\(([^)]*)\)", re.S)
    for m in pattern.finditer(text):
        out.append(html.escape(unescape_plain(text[pos:m.start()]), quote=False))
        if m.group(1):
            out.append(html.escape(m.group(1), quote=False))
        elif m.group(2) is not None:
            out.append("<code>%s</code>" % html.escape(m.group(2), quote=False))
        elif m.group(3) is not None:
            out.append("<strong>%s</strong>" % html.escape(m.group(3), quote=False))
        elif m.group(4) is not None:
            out.append("<em>%s</em>" % html.escape(m.group(4), quote=False))
        else:
            out.append('<a href="%s">%s</a>' % (
                html.escape(m.group(6), quote=True),
                html.escape(m.group(5), quote=False)))
        pos = m.end()
    out.append(html.escape(unescape_plain(text[pos:]), quote=False))
    result = "".join(out)
    for index, tag in enumerate(raw):
        result = result.replace("\x00%d\x00" % index, tag)
    return result


def unescape_plain(chunk):
    return re.sub(r"\\([\\`*\[\]])", r"\1", chunk)


def balanced(fragment):
    """True when every element opened in the fragment is closed inside it."""
    stack = []
    for m in TOKEN.finditer(fragment):
        tok = m.group(0)
        if tok.startswith("<!"):
            continue
        name = NAME.match(tok).group(1).lower()
        if tok.startswith("</"):
            if not stack or stack[-1] != name:
                return False
            stack.pop()
        elif name not in VOID and not tok.endswith("/>"):
            stack.append(name)
    return not stack
