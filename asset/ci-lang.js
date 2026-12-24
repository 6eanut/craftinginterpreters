// Language switch for the translated site.
//
// The head of every page already set the mode class before first paint:
//   ci-zh-only  仅中文     the English half of every block is dropped
//   ci-en-zh    中英对照   Chinese shows; a click reveals the English above it
//   ci-new      新版中文   the new translation replaces the old one; the
//                          English half behaves as in 中英对照
// This file builds the button, keeps the choice in localStorage, parks the
// aside anchors in whichever Chinese half is showing, and handles the clicks.
(function () {
  var KEY = 'ci-lang-mode';
  var MODES = ['zh-only', 'en-zh', 'new'];
  var root = document.documentElement;
  var parked = [];

  function forEach(list, fn) {
    Array.prototype.forEach.call(list, fn);
  }

  function read() {
    try {
      var mode = localStorage.getItem(KEY);
      return MODES.indexOf(mode) === -1 ? 'zh-only' : mode;
    } catch (e) {
      return 'zh-only';
    }
  }

  function write(mode) {
    try {
      localStorage.setItem(KEY, mode);
    } catch (e) {
      /* private mode: the choice just does not survive a reload */
    }
  }

  function refreshAsides() {
    // The page just changed height: let the site re-place its asides.
    if (typeof window.refreshAsides === 'function') window.refreshAsides();
  }

  // Asides are positioned next to <span name="..."> anchors. An anchor inside
  // a hidden English half has no box, so it is parked at the start of the
  // Chinese half that is showing, and put back, words and all, when that
  // English is revealed.
  function partnerOf(english) {
    var wantNew = root.classList.contains('ci-new');
    var node = english.nextElementSibling;
    while (node) {
      var isNew = node.classList.contains('ci-zh2');
      if ((node.classList.contains('ci-zh') || isNew) && isNew === wantNew) {
        return node;
      }
      node = node.nextElementSibling;
    }
    return null;
  }

  function hidden(english) {
    // The English half of an already translated block is hidden in every mode;
    // the English of a block that had no translation is hidden in 新版中文 only.
    return !english.classList.contains('ci-en2') ||
      root.classList.contains('ci-new');
  }

  function park(span) {
    if (span.ciParked) return;
    var english = span.closest('span.ci-en, .ci-en2');
    if (!english || !hidden(english)) return;
    var chinese = partnerOf(english);
    if (!chinese) return;
    var holder = document.createComment('ci-anchor');
    span.parentNode.insertBefore(holder, span);
    var children = Array.prototype.slice.call(span.childNodes);
    while (span.firstChild) span.removeChild(span.firstChild);
    span.appendChild(document.createTextNode(' '));
    chinese.insertBefore(span, chinese.firstChild);
    span.ciParked = { holder: holder, children: children };
    parked.push(span);
  }

  function unpark(span) {
    var info = span.ciParked;
    if (!info) return;
    info.holder.parentNode.insertBefore(span, info.holder);
    info.holder.parentNode.removeChild(info.holder);
    while (span.firstChild) span.removeChild(span.firstChild);
    info.children.forEach(function (child) { span.appendChild(child); });
    span.ciParked = null;
  }

  function parkAll() {
    var selector = root.classList.contains('ci-new')
      ? 'span.ci-en span[name], .ci-en2 span[name]'
      : 'span.ci-en span[name]';
    forEach(document.querySelectorAll(selector), park);
  }

  function anchorsIn(block, parkNow) {
    forEach(block.querySelectorAll('span[name]'), parkNow ? park : unpark);
  }

  // Mark what can be clicked: a block that holds an English half, and the
  // paragraphs of a chapter epigraph (whose English is a paragraph of its own
  // rather than a span).
  function markToggles() {
    forEach(document.querySelectorAll('span.ci-zh, span.ci-zh2'), function (span) {
      var block = span.parentElement;
      if (!block || span.closest('nav')) return;
      if (block.querySelector(':scope > span.ci-en') ||
          block.querySelector(':scope > .ci-en2')) {
        block.classList.add('ci-toggle');
      }
    });
    forEach(document.querySelectorAll('p.ci-en'), function (english) {
      english.classList.add('ci-toggle');
      forEach(english.parentElement.querySelectorAll(':scope > p'), function (p) {
        if (p.classList.contains('ci-zh') || p.classList.contains('ci-zh2')) {
          p.classList.add('ci-toggle');
        }
      });
    });
  }

  function toggle(event) {
    if (!root.classList.contains('ci-en-zh') && !root.classList.contains('ci-new')) {
      return;
    }
    var target = event.target;
    if (!target || !target.closest || target.closest('nav')) return;
    if (window.getSelection && String(window.getSelection())) return;
    var link = target.closest('a[href]');
    if (link && link.getAttribute('href').charAt(0) !== '#') return;

    var half = target.closest('span.ci-zh, span.ci-zh2, span.ci-en, .ci-en2');
    if (half) {
      var block = half.parentElement;
      if (block && (block.querySelector(':scope > span.ci-en') ||
                    block.querySelector(':scope > .ci-en2'))) {
        anchorsIn(block, !block.classList.toggle('ci-open'));
        refreshAsides();
        return;
      }
    }

    var quote = target.closest('p.ci-toggle');
    if (!quote) return;
    var english = quote.classList.contains('ci-en')
      ? quote : quote.parentElement.querySelector(':scope > p.ci-en');
    if (english) {
      english.classList.toggle('ci-open');
      refreshAsides();
    }
  }

  function apply(mode) {
    root.classList.toggle('ci-zh-only', mode === 'zh-only');
    root.classList.toggle('ci-en-zh', mode === 'en-zh');
    root.classList.toggle('ci-new', mode === 'new');

    // Every block starts closed, and the English half is hidden either way.
    forEach(document.querySelectorAll('.ci-open'), function (element) {
      element.classList.remove('ci-open');
    });
    while (parked.length) unpark(parked.pop());
    parkAll();

    forEach(document.querySelectorAll('#ci-lang button'), function (button) {
      button.setAttribute('aria-pressed',
        String(button.getAttribute('data-mode') === mode));
    });

    refreshAsides();
  }

  function build() {
    var box = document.createElement('div');
    box.id = 'ci-lang';
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', '显示语言');
    [['zh-only', '仅中文', '只显示中文'],
     ['en-zh', '中英对照', '显示中文，点击段落可展开或收起对应的英文'],
     ['new', '新版中文', '用新译文替换现有中文，点击段落可展开或收起对应的英文']
    ].forEach(function (item) {
      var button = document.createElement('button');
      button.type = 'button';
      button.title = item[2];
      button.setAttribute('data-mode', item[0]);
      button.textContent = item[1];
      button.addEventListener('click', function () {
        write(item[0]);
        apply(item[0]);
      });
      box.appendChild(button);
    });
    document.body.appendChild(box);
    document.addEventListener('click', toggle);
  }

  function start() {
    markToggles();
    build();
    apply(read());
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
