/*
 * ЛР3 (задание 2): переключатель тёмной/светлой темы.
 *  - выбранная тема сохраняется в localStorage (ключ rentcar-theme) и восстанавливается
 *    при каждой загрузке страницы (встроенный скрипт в <head> base.html ставит data-theme до отрисовки);
 *  - сами цвета темы описаны в static/css/lr3.css: блок html[data-theme="dark"].
 * Кнопка есть в шапке base.html, поэтому тема работает на всех страницах сайта.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'rentcar-theme';
  var root = document.documentElement;
  var button = document.querySelector('[data-theme-toggle]');
  if (!button) { return; }

  function currentTheme() {
    return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  function apply(theme) {
    root.setAttribute('data-theme', theme);
    var dark = theme === 'dark';
    button.setAttribute('aria-pressed', String(dark));
    button.textContent = dark ? '☀ Светлая' : '🌙 Тёмная';
  }

  function save(theme) {
    try { localStorage.setItem(STORAGE_KEY, theme); } catch (e) { /* хранилище недоступно */ }
  }

  button.hidden = false;                       // без JavaScript кнопка скрыта: она бы ничего не делала
  apply(currentTheme());

  button.addEventListener('click', function () {
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    apply(next);
    save(next);
  });
}());
