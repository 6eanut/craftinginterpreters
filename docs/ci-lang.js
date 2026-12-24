// Language switch for the translated site.
//
// The head of every page already set the mode class (ci-zh-only or ci-en-zh)
// before first paint; this file only builds the button, keeps the choice in
// localStorage and moves the aside anchors out of the hidden English text.
(function () {
  var KEY = 'ci-lang-mode';
  var root = document.documentElement;
  var moved = [];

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

  // Asides are positioned next to <span name="..."> anchors. An anchor inside
  // hidden English text has no box, so park it at the start of the Chinese
  // half while that half is the only one showing. An anchor that wraps English
  // words must not drag them along, so its content is put back on return.
  function anchors(zhOnly) {
    if (zhOnly) {
      var spans = document.querySelectorAll('.ci-en span[name]');
      Array.prototype.forEach.call(spans, function (span) {
        var english = span.closest('.ci-en');
        var chinese = english && english.nextElementSibling;
        if (!chinese || !chinese.classList.contains('ci-zh')) return;
        var holder = document.createComment('ci-anchor');
        span.parentNode.insertBefore(holder, span);
        var children = Array.prototype.slice.call(span.childNodes);
        while (span.firstChild) span.removeChild(span.firstChild);
        span.appendChild(document.createTextNode(' '));
        chinese.insertBefore(span, chinese.firstChild);
        moved.push([span, holder, children]);
      });
    } else {
      while (moved.length) {
        var pair = moved.pop();
        pair[1].parentNode.insertBefore(pair[0], pair[1]);
        pair[1].parentNode.removeChild(pair[1]);
        while (pair[0].firstChild) pair[0].removeChild(pair[0].firstChild);
        pair[2].forEach(function (child) { pair[0].appendChild(child); });
      }
    }
  }

  function apply(mode) {
    root.classList.toggle('ci-zh-only', mode === 'zh-only');
    root.classList.toggle('ci-en-zh', mode === 'en-zh');
    anchors(mode === 'zh-only');

    var buttons = document.querySelectorAll('#ci-lang button');
    Array.prototype.forEach.call(buttons, function (button) {
      button.setAttribute('aria-pressed',
        String(button.getAttribute('data-mode') === mode));
    });

    // The page just changed height: let the site re-place its asides.
    if (typeof window.refreshAsides === 'function') window.refreshAsides();
  }

  function build() {
    var box = document.createElement('div');
    box.id = 'ci-lang';
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', '显示语言');
    [['zh-only', '仅中文'], ['en-zh', '中英对照']].forEach(function (item) {
      var button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('data-mode', item[0]);
      button.textContent = item[1];
      button.addEventListener('click', function () {
        write(item[0]);
        apply(item[0]);
      });
      box.appendChild(button);
    });
    document.body.appendChild(box);
  }

  function start() {
    build();
    apply(read() === 'en-zh' ? 'en-zh' : 'zh-only');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
