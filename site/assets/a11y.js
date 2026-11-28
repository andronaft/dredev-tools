// Accessibility helpers shared by every calculator page and embed (WCAG 3.3.1 error identification).
// A number field holding something that is not a number gets aria-invalid and a short text message under it,
// tied to the field with aria-describedby, so a screen reader says what is wrong instead of a bare "–" result.
(function () {
  'use strict';
  var uk = document.documentElement.lang === 'uk';
  var MSG = uk ? 'Введіть число, наприклад 12,5' : 'Enter a number, for example 12.5';
  function check(input) {
    var raw = input.value.trim().replace(/\s/g, '').replace(',', '.');
    var bad = raw !== '' && !/^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i.test(raw);
    var id = (input.id || '') + '-error';
    var msg = document.getElementById(id);
    if (bad) {
      input.setAttribute('aria-invalid', 'true');
      if (!msg) {
        msg = document.createElement('span');
        msg.className = 'field-error';
        msg.id = id;
        msg.textContent = MSG;
        input.insertAdjacentElement('afterend', msg);
        var d = input.getAttribute('aria-describedby');
        input.setAttribute('aria-describedby', d ? d + ' ' + id : id);
      }
    } else if (input.hasAttribute('aria-invalid')) {
      input.removeAttribute('aria-invalid');
      if (msg) msg.remove();
      var rest = (input.getAttribute('aria-describedby') || '').split(' ').filter(function (x) { return x && x !== id; });
      if (rest.length) input.setAttribute('aria-describedby', rest.join(' ')); else input.removeAttribute('aria-describedby');
    }
  }
  document.addEventListener('input', function (e) {
    var t = e.target;
    if (t && t.id && t.matches && t.matches('input[inputmode="decimal"], input[inputmode="numeric"], input[type="number"]')) check(t);
  });
})();
