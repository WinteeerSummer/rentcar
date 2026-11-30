/*
 * ЛР3 (задание 11, вариант 20): анимация при прокрутке — машины подъезжают к знаку «Car rental».
 * Положение машин вычисляется из прогресса прокрутки области .scroll-stage (0…1) на событии scroll:
 * при прокрутке вниз машины едут к знаку, при прокрутке вверх — возвращаются (обратный порядок).
 * Дополнительно: блоки [data-reveal] плавно появляются при входе в область просмотра (IntersectionObserver).
 */
(function () {
  'use strict';

  var stage = document.querySelector('[data-scroll-stage]');
  var cars = Array.prototype.slice.call(document.querySelectorAll('[data-scroll-car]'));
  var output = document.getElementById('scroll-progress');
  var START_X = -260;                                  // за левым краем сцены

  function progress() {
    var rect = stage.getBoundingClientRect();
    var scrollable = rect.height - window.innerHeight;
    if (scrollable <= 0) { return 1; }
    return Math.min(1, Math.max(0, -rect.top / scrollable));
  }

  var ticking = false;
  function update() {
    ticking = false;
    var p = progress();
    cars.forEach(function (car) {
      var stop = parseFloat(car.getAttribute('data-stop'));
      var lane = parseFloat(car.getAttribute('data-lane'));
      var x = START_X + (stop - START_X) * p;
      car.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + (lane - 100) + ')');
    });
    if (output) { output.textContent = Math.round(p * 100) + '%'; }
  }

  function onScroll() {
    if (!ticking) {                                    // не чаще одного пересчёта за кадр
      ticking = true;
      window.requestAnimationFrame(update);
    }
  }

  if (stage && cars.length) {
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    update();
  }

  var blocks = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        entry.target.classList.toggle('is-visible', entry.isIntersecting);   // вышел из области — скрывается снова
      });
    }, { threshold: 0.25 });
    blocks.forEach(function (block) { observer.observe(block); });
  } else {
    blocks.forEach(function (block) { block.classList.add('is-visible'); });
  }
}());
