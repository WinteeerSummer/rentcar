/*
 * ЛР3: кнопка «Наверх» — пример привязки к событию прокрутки (scroll).
 * Пока страница прокручена меньше чем на 400 пикселей, кнопка скрыта.
 */
(function () {
  'use strict';

  var button = document.querySelector('[data-to-top]');
  if (!button) { return; }

  var SHOW_AFTER = 400;

  function update() {
    button.hidden = window.scrollY < SHOW_AFTER;     // scrollY — на сколько пикселей прокручена страница
  }

  window.addEventListener('scroll', update, { passive: true });
  button.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
  update();
}());
