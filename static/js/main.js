/* RentCar — небольшие улучшения интерфейса (сайт работает и без JavaScript) */
(function () {
  'use strict';

  /* 1. Баннер-слайдер: кнопки «назад/вперёд» и автопрокрутка */
  document.querySelectorAll('[data-banner]').forEach(function (banner) {
    if (banner.hasAttribute('data-slider')) { return; }   // ЛР3: такой баннер оживляет класс Slider (slider.js)
    var track = banner.querySelector('.banner__track');
    var slides = banner.querySelectorAll('.banner__slide');
    if (!track || slides.length < 2) { return; }

    function addButton(cls, label, text, step) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'banner__btn ' + cls;
      btn.setAttribute('aria-label', label);
      btn.textContent = text;
      btn.addEventListener('click', function () { go(step); });
      banner.appendChild(btn);
    }

    function go(step) {
      var width = track.clientWidth;
      var index = Math.round(track.scrollLeft / width) + step;
      if (index >= slides.length) { index = 0; }
      if (index < 0) { index = slides.length - 1; }
      track.scrollTo({ left: index * width, behavior: 'smooth' });
    }

    addButton('banner__btn--prev', 'Предыдущий баннер', '‹', -1);
    addButton('banner__btn--next', 'Следующий баннер', '›', 1);

    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduce) {
      var timer = setInterval(function () { go(1); }, 6000);
      ['mouseenter', 'focusin', 'touchstart'].forEach(function (name) {
        banner.addEventListener(name, function () { clearInterval(timer); }, { once: true });
      });
    }
  });

  /* 2. Понятные сообщения клиентской валидации для полей с pattern + data-error */
  document.querySelectorAll('input[pattern][data-error]').forEach(function (input) {
    function check() {
      input.setCustomValidity('');
      if (input.validity.patternMismatch) {
        input.setCustomValidity(input.getAttribute('data-error'));
      }
    }
    input.addEventListener('input', check);
    check();
  });

  /* 3. Демонстрация: изменение текста кнопки и вывод значения ползунка (страница-справочник) */
  var rename = document.querySelector('[data-rename-button]');
  if (rename) {
    rename.addEventListener('click', function () {
      rename.value = rename.value === 'Нажми меня' ? 'Нажато!' : 'Нажми меня';
    });
  }
  document.querySelectorAll('input[type="range"][data-output]').forEach(function (range) {
    var out = document.getElementById(range.getAttribute('data-output'));
    if (!out) { return; }
    function show() { out.value = range.value; }
    range.addEventListener('input', show);
    show();
  });
})();
