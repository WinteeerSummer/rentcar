/*
 * ЛР3 (задание 6): эффект объёма и параллакса для карточек товаров (автомобилей).
 * При движении мыши карточка наклоняется (CSS 3D-трансформация perspective + rotateX/rotateY),
 * а фотография внутри смещается в обратную сторону — получается параллакс.
 * Обрабатываются события mousemove (пересчёт наклона) и mouseleave (возврат в исходное положение).
 */
(function () {
  'use strict';

  var supportsHover = window.matchMedia && window.matchMedia('(hover: hover)').matches;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!supportsHover || reduceMotion) { return; }

  var MAX_TILT = 9;            // максимальный угол наклона, градусы
  var MAX_SHIFT = 10;          // максимальное смещение картинки, пиксели

  function tilt(card) {
    var image = card.querySelector('img');
    card.classList.add('tilt');

    card.addEventListener('mousemove', function (event) {
      var rect = card.getBoundingClientRect();
      var x = (event.clientX - rect.left) / rect.width - 0.5;     // от -0.5 (слева) до 0.5 (справа)
      var y = (event.clientY - rect.top) / rect.height - 0.5;     // от -0.5 (сверху) до 0.5 (снизу)
      card.style.transform =
        'perspective(800px) rotateX(' + (-y * MAX_TILT * 2).toFixed(2) + 'deg) ' +
        'rotateY(' + (x * MAX_TILT * 2).toFixed(2) + 'deg) translateZ(10px)';
      if (image) {
        image.style.transform = 'translate(' + (-x * MAX_SHIFT).toFixed(1) + 'px, ' + (-y * MAX_SHIFT).toFixed(1) + 'px) scale(1.08)';
      }
    });

    card.addEventListener('mouseleave', function () {
      card.style.transform = '';
      if (image) { image.style.transform = ''; }
    });
  }

  document.querySelectorAll('.grid > .card').forEach(tilt);
}());
