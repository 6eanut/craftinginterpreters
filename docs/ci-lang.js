// Language switch for the translated site.
//
// The head of every page already set the mode class (ci-zh-only or ci-en-zh)
// before first paint. "仅中文" drops the English half of every block.
// "中英对照" shows the Chinese half and reveals the English above it when the
// block is clicked. This file builds the button, keeps the choice in
// localStorage, parks the aside anchors in the Chinese half and handles the
// click-to-reveal.
(function () {
  var KEY = 'ci-lang-mode';
  var root = document.documentElement;

  function read() {
    try {
      return localStorage.getItem(KEY);
    } catch (e) {
      return null;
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

  // Asides are positioned next to <span name="..."> anchors. The English half
  // is hidden by default in both modes, so an anchor inside it has no box:
  // park it at the start of the Chinese half, and put it back, words and all,
  // while that block's English is showing.
  function park(span) {
    if (span.ciParked) return;
    var english = span.closest('span.ci-en');
    var chinese = english && english.nextElementSibling;
    if (!chinese || !chinese.classList.contains('ci-zh')) return;
    var holder = document.createComment('ci-anchor');
    span.parentNode.insertBefore(holder, span);
    var children = Array.prototype.slice.call(span.childNodes);
    while (span.firstChild) span.removeChild(span.firstChild);
    span.appendChild(document.createTextNode(' '));
    chinese.insertBefore(span, chinese.firstChild);
    span.ciParked = { holder: holder, children: children };
  }

  function unpark(span) {
    var parked = span.ciParked;
    if (!parked) return;
    parked.holder.parentNode.insertBefore(span, parked.holder);
    parked.holder.parentNode.removeChild(parked.holder);
    while (span.firstChild) span.removeChild(span.firstChild);
    parked.children.forEach(function (child) { span.appendChild(child); });
    span.ciParked = null;
  }

  function parkAll() {
    Array.prototype.forEach.call(document.querySelectorAll('span.ci-en span[name]'),
      park);
  }

  function anchorsIn(block, parkNow) {
    Array.prototype.forEach.call(block.querySelectorAll('span[name]'),
      function (span) {
        if (parkNow) {
          if (!span.ciParked && span.closest('span.ci-en')) park(span);
        } else if (span.ciParked) {
          unpark(span);
        }
      });
  }

  // Mark what can be clicked: the block that holds a Chinese half, and the
  // Chinese paragraph of a chapter epigraph (whose English is a paragraph of
  // its own rather than a span).
  function markToggles() {
    Array.prototype.forEach.call(document.querySelectorAll('span.ci-zh'),
      function (span) {
        var block = span.parentElement;
        if (!block || span.closest('nav')) return;
        if (block.querySelector(':scope > span.ci-en')) {
          block.classList.add('ci-toggle');
        }
      });
    Array.prototype.forEach.call(document.querySelectorAll('p.ci-en'),
      function (english) {
        var chinese = english.nextElementSibling;
        if (chinese) chinese.classList.add('ci-toggle');
        english.classList.add('ci-toggle');
      });
  }

  function toggle(event) {
    if (!root.classList.contains('ci-en-zh')) return;
    var target = event.target;
    if (!target || !target.closest || target.closest('nav')) return;
    if (window.getSelection && String(window.getSelection())) return;
    var link = target.closest('a[href]');
    if (link && link.getAttribute('href').charAt(0) !== '#') return;

    var half = target.closest('span.ci-zh, span.ci-en');
    if (half) {
      var block = half.parentElement;
      if (block && block.querySelector(':scope > span.ci-en')) {
        var open = block.classList.toggle('ci-open');
        anchorsIn(block, !open);
        refreshAsides();
        return;
      }
    }

    // Epigraph: the English quotation is the paragraph before the Chinese one.
    var quote = target.closest('p.ci-toggle');
    if (!quote) return;
    var english = quote.classList.contains('ci-en')
      ? quote : quote.previousElementSibling;
    if (english && english.classList.contains('ci-en')) {
      english.classList.toggle('ci-open');
      refreshAsides();
    }
  }

  function apply(mode) {
    root.classList.toggle('ci-zh-only', mode === 'zh-only');
    root.classList.toggle('ci-en-zh', mode === 'en-zh');

    // Every block starts closed, and the English half is hidden either way.
    Array.prototype.forEach.call(document.querySelectorAll('.ci-open'),
      function (element) { element.classList.remove('ci-open'); });
    parkAll();

    var buttons = document.querySelectorAll('#ci-lang button');
    Array.prototype.forEach.call(buttons, function (button) {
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
     ['en-zh', '中英对照', '显示中文，点击段落可展开或收起对应的英文']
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
    apply(read() === 'en-zh' ? 'en-zh' : 'zh-only');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
