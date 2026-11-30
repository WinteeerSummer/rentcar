/*
 * ЛР3 (задание 1): слайдер из картинок баннера (ЛР1). Реализован классом Slider.
 *
 * Параметры (передаются конструктору или читаются из data-атрибутов элемента <section data-slider>):
 *   loop           — листать по кругу (с последнего слайда «далее» ведёт на первый);        data-loop
 *   navs           — показывать стрелки «назад/вперёд»;                                       data-navs
 *   pags           — показывать пагинацию (точки), клик по точке открывает нужный слайд;     data-pags
 *   auto           — автоматическая смена слайдов;                                            data-auto
 *   stopMouseHover — при наведении мыши автосмена останавливается, при уходе — продолжается; data-stop-mouse-hover
 *   delay          — секунд на показ слайда (если не указано — 5). Задаёт администратор.      data-delay
 * Каждый слайд — ссылка на свою страницу; у слайда есть подпись (figcaption) и счётчик «1 / 3».
 */
(function (global) {
  'use strict';

  var DEFAULTS = {
    loop: true,
    navs: true,
    pags: true,
    auto: true,
    stopMouseHover: true,
    delay: 5
  };

  class Slider {
    constructor(root, options) {
      this.root = root;
      this.track = root.querySelector('.banner__track');
      this.slides = Array.prototype.slice.call(root.querySelectorAll('.banner__slide'));
      this.options = Object.assign({}, DEFAULTS, options);
      this.index = 0;
      this.timerId = null;                     // id таймера автосмены — по нему останавливаем setInterval

      if (!this.track || this.slides.length < 2) { return; }
      this.init();
    }

    /** Читает параметры из data-атрибутов: data-loop="false" → loop: false. */
    static readOptions(root) {
      function bool(name, fallback) {
        var value = root.getAttribute('data-' + name);
        return value === null ? fallback : value === 'true';
      }
      var delay = parseFloat(root.getAttribute('data-delay'));
      return {
        loop: bool('loop', DEFAULTS.loop),
        navs: bool('navs', DEFAULTS.navs),
        pags: bool('pags', DEFAULTS.pags),
        auto: bool('auto', DEFAULTS.auto),
        stopMouseHover: bool('stop-mouse-hover', DEFAULTS.stopMouseHover),
        delay: delay > 0 ? delay : DEFAULTS.delay
      };
    }

    init() {
      this.root.classList.add('slider--js');
      this.counter = this.createElement('p', 'slider__counter');
      this.counter.setAttribute('aria-live', 'off');
      this.root.appendChild(this.counter);

      if (this.options.navs) {
        this.prevButton = this.createButton('banner__btn banner__btn--prev', 'Предыдущий слайд', '‹', -1);
        this.nextButton = this.createButton('banner__btn banner__btn--next', 'Следующий слайд', '›', 1);
      }
      if (this.options.pags) {
        this.buildPagination();
      }
      if (this.options.stopMouseHover) {
        // Наведение мыши: событие mouseenter останавливает таймер по его id, mouseleave запускает снова
        this.root.addEventListener('mouseenter', () => this.stopAuto());
        this.root.addEventListener('mouseleave', () => this.startAuto());
        this.root.addEventListener('focusin', () => this.stopAuto());
        this.root.addEventListener('focusout', () => this.startAuto());
      }
      this.render();
      this.startAuto();
    }

    createElement(tag, className) {
      var element = document.createElement(tag);
      element.className = className;
      return element;
    }

    createButton(className, label, text, step) {
      var button = this.createElement('button', className);
      button.type = 'button';
      button.setAttribute('aria-label', label);
      button.textContent = text;
      button.addEventListener('click', () => { this.go(this.index + step); });
      this.root.appendChild(button);
      return button;
    }

    buildPagination() {
      this.pagination = this.createElement('div', 'slider__pags');
      this.dots = this.slides.map((slide, i) => {
        var dot = this.createElement('button', 'slider__dot');
        dot.type = 'button';
        dot.setAttribute('aria-label', 'Слайд ' + (i + 1) + ' из ' + this.slides.length);
        dot.addEventListener('click', () => { this.go(i); });   // клик по точке — переход на нужный слайд
        this.pagination.appendChild(dot);
        return dot;
      });
      this.root.appendChild(this.pagination);
    }

    /** Переход к слайду number с учётом параметра loop. */
    go(number) {
      var last = this.slides.length - 1;
      if (number > last) { number = this.options.loop ? 0 : last; }
      if (number < 0) { number = this.options.loop ? last : 0; }
      this.index = number;
      this.render();
    }

    next() { this.go(this.index + 1); }
    prev() { this.go(this.index - 1); }

    render() {
      var last = this.slides.length - 1;
      this.track.style.transform = 'translateX(-' + (this.index * 100) + '%)';
      this.counter.textContent = (this.index + 1) + ' / ' + this.slides.length;
      this.slides.forEach((slide, i) => {
        slide.setAttribute('aria-hidden', i === this.index ? 'false' : 'true');
        // невидимые слайды не должны получать фокус клавиатурой
        slide.querySelector('a').tabIndex = i === this.index ? 0 : -1;
      });
      if (this.dots) {
        this.dots.forEach((dot, i) => {
          if (i === this.index) { dot.setAttribute('aria-current', 'true'); } else { dot.removeAttribute('aria-current'); }
        });
      }
      if (this.prevButton && !this.options.loop) {
        this.prevButton.disabled = this.index === 0;
        this.nextButton.disabled = this.index === last;
      }
    }

    /** Запуск автосмены: setInterval возвращает id таймера, он нужен для clearInterval. */
    startAuto() {
      if (!this.options.auto) { return; }
      this.stopAuto();
      this.timerId = setInterval(() => this.next(), this.options.delay * 1000);
    }

    stopAuto() {
      if (this.timerId !== null) {
        clearInterval(this.timerId);
        this.timerId = null;
      }
    }

    /** Новое время показа (секунд): применяется сразу, без перезагрузки страницы. */
    setDelay(seconds) {
      this.options.delay = seconds;
      this.root.setAttribute('data-delay', String(seconds));
      this.startAuto();
    }
  }

  global.Slider = Slider;

  // Инициализация всех слайдеров страницы
  document.querySelectorAll('[data-slider]').forEach(function (root) {
    root.slider = new Slider(root, Slider.readOptions(root));
  });

  /* ── Администратор: форма изменения времени показа слайда (есть в разметке только у сотрудников) ── */
  var form = document.querySelector('[data-slider-delay-form]');
  if (!form) { return; }

  var input = form.querySelector('input[name="delay"]');
  var status = form.querySelector('[data-slider-delay-status]');
  var banner = document.querySelector('[data-slider]');

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var token = form.querySelector('input[name="csrfmiddlewaretoken"]');
    var seconds = parseInt(input.value, 10);
    if (!(seconds >= 1 && seconds <= 60)) {
      status.textContent = 'Введите целое число секунд от 1 до 60.';
      return;
    }
    var run = global.Preloader ? global.Preloader.run : function (task) { return Promise.resolve().then(task); };
    run(function () {
      return fetch(form.getAttribute('data-url'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token ? token.value : '' },
        credentials: 'same-origin',
        body: JSON.stringify({ delay: seconds })
      }).then(function (response) {
        return response.json().then(function (data) { return { status: response.status, data: data }; });
      });
    }).then(function (result) {
      if (result.data.ok) {
        status.textContent = 'Сохранено: слайды меняются каждые ' + result.data.delay + ' сек.';
        if (banner && banner.slider) { banner.slider.setDelay(result.data.delay); }
      } else {
        status.textContent = result.data.error || 'Не удалось сохранить значение.';
      }
    }).catch(function () {
      status.textContent = 'Ошибка сети: значение не сохранено.';
    });
  });
}(window));
