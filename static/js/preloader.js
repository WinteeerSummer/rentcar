/*
 * ЛР3: использование прелоадера из ЛР2 при выполнении операций.
 * Прелоадер (templates/includes/preloader.html) лежит внизу страницы и анимируется CSS.
 * Пока выполняется операция, на <body> ставится класс is-busy — стили lr3.css показывают
 * прелоадер поверх страницы. Использование: Preloader.run(function () { return fetch(...); })
 */
(function (global) {
  'use strict';

  var busyCount = 0;                         // сколько операций выполняется одновременно
  var MIN_TIME = 400;                        // минимум мс, чтобы прелоадер успел показаться

  function show() {
    busyCount += 1;
    document.body.classList.add('is-busy');
    document.body.setAttribute('aria-busy', 'true');
  }

  function hide() {
    busyCount = Math.max(0, busyCount - 1);
    if (busyCount === 0) {
      document.body.classList.remove('is-busy');
      document.body.removeAttribute('aria-busy');
    }
  }

  /**
   * Выполняет операцию (функцию, возвращающую значение или Promise) под прелоадером.
   * Возвращает Promise с результатом операции.
   */
  function run(task, minTime) {
    var started = Date.now();
    var wait = minTime === undefined ? MIN_TIME : minTime;
    show();

    function finish() {
      var rest = Math.max(0, wait - (Date.now() - started));
      return new Promise(function (resolve) { setTimeout(resolve, rest); }).then(hide);
    }

    return Promise.resolve()
      .then(task)
      .then(
        function (result) { return finish().then(function () { return result; }); },
        function (error) { return finish().then(function () { throw error; }); }
      );
  }

  global.Preloader = { show: show, hide: hide, run: run };
}(window));
