#!/usr/bin/env python3
"""Add the language switch to the built site.

Copies asset/ci-lang.css and asset/ci-lang.js into docs/, links them from every
page and sets the mode class before first paint, so that a reader who picked
"中英对照" never sees a flash of the Chinese-only layout. The Google Analytics
snippet of the upstream site is dropped: it reports to the upstream author's
property, not to this one.

Run after split_lang.py, and again after every rebuild of docs/; pages that
already link ci-lang.css are left alone.

    python3 script/add_lang_switch.py docs asset
"""

import re
import shutil
import sys
from pathlib import Path

HEAD = """<link rel="stylesheet" type="text/css" href="ci-lang.css" />
<script>
(function () {
  var mode = 'zh-only';
  try {
    var saved = localStorage.getItem('ci-lang-mode');
    if (saved === 'en-zh' || saved === 'new') mode = saved;
  } catch (e) {}
  document.documentElement.className += ' ci-' + mode;
})();
</script>
<script src="ci-lang.js" defer></script>
"""

ANALYTICS = re.compile(
    r"[ \t]*<!--\s*Google analytics\s*-->\s*<script>(?:(?!</script>).)*"
    r"google-analytics\.com/analytics\.js(?:(?!</script>).)*</script>\s*",
    re.S | re.I)


def main():
    docs, asset = Path(sys.argv[1]), Path(sys.argv[2])
    for name in ("ci-lang.css", "ci-lang.js"):
        shutil.copyfile(asset / name, docs / name)

    touched = skipped = 0
    for page in sorted(docs.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        if "ci-lang.css" in text:
            skipped += 1
            continue
        if "</head>" not in text:
            print(f"no </head> in {page.name}, skipped")
            skipped += 1
            continue
        text = ANALYTICS.sub("", text)
        text = text.replace("</head>", HEAD + "</head>", 1)
        page.write_text(text, encoding="utf-8")
        touched += 1

    # Serve the folder as plain files: no Jekyll pass over the book.
    (docs / ".nojekyll").write_text("", encoding="utf-8")
    print(f"linked {touched} pages, left {skipped} alone")


if __name__ == "__main__":
    sys.exit(main())
