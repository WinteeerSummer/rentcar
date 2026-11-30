/*
 * ЛР3 (задание 7): запрос даты рождения при заходе на сайт.
 *  - дата проверяется (пусто, не дата, дата в будущем, нереальный год);
 *  - считается количество полных лет;
 *  - совершеннолетним показывается день недели, на который приходится введённая дата;
 *  - несовершеннолетним — alert о необходимости разрешения родителей.
 * Ответ запоминается в sessionStorage: при новом заходе на сайт (новая вкладка/сессия) вопрос задаётся снова.
 */
(function (global) {
  'use strict';

  var STORAGE_KEY = 'rentcar-age-ok';
  var ADULT_AGE = 18;
  var MAX_AGE = 120;
  // «родился в …» — нужная форма предлога и дня недели; индекс = Date.getDay() (0 — воскресенье)
  var WEEKDAYS = ['в воскресенье', 'в понедельник', 'во вторник', 'в среду', 'в четверг', 'в пятницу', 'в субботу'];

  /** Строка YYYY-MM-DD → Date (локальная полночь) или null, если дата несуществующая. */
  function parseDate(value) {
    var match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value || '').trim());
    if (!match) { return null; }
    var year = Number(match[1]);
    var month = Number(match[2]) - 1;
    var day = Number(match[3]);
    var date = new Date(year, month, day);
    var real = date.getFullYear() === year && date.getMonth() === month && date.getDate() === day;
    return real ? date : null;
  }

  /** Полных лет на дату today: если день рождения в этом году ещё не наступил — минус один год. */
  function calcAge(birth, today) {
    var age = today.getFullYear() - birth.getFullYear();
    var monthDiff = today.getMonth() - birth.getMonth();
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
      age -= 1;
    }
    return age;
  }

  /** Проверка введённой даты. Возвращает { ok, message, age, adult, weekday }. */
  function validate(value, today) {
    var now = today || new Date();
    var todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    if (!String(value || '').trim()) {
      return { ok: false, message: 'Введите дату рождения.' };
    }
    var birth = parseDate(value);
    if (!birth) {
      return { ok: false, message: 'Такой даты не существует. Проверьте день, месяц и год.' };
    }
    if (birth > todayStart) {
      return { ok: false, message: 'Дата рождения не может быть в будущем.' };
    }
    var age = calcAge(birth, todayStart);
    if (age > MAX_AGE) {
      return { ok: false, message: 'Проверьте год рождения: возраст не может быть больше ' + MAX_AGE + ' лет.' };
    }
    return {
      ok: true,
      age: age,
      adult: age >= ADULT_AGE,
      weekday: WEEKDAYS[birth.getDay()],
      message: ''
    };
  }

  function pluralYears(n) {
    var last = n % 10;
    var lastTwo = n % 100;
    if (lastTwo >= 11 && lastTwo <= 14) { return 'лет'; }
    if (last === 1) { return 'год'; }
    if (last >= 2 && last <= 4) { return 'года'; }
    return 'лет';
  }

  global.AgeGate = { parseDate: parseDate, calcAge: calcAge, validate: validate, pluralYears: pluralYears };

  /* ── Интерфейс: диалог <dialog id="age-gate"> ── */
  var dialog = document.getElementById('age-gate');
  if (!dialog || typeof dialog.showModal !== 'function') { return; }

  var form = dialog.querySelector('form');
  var input = document.getElementById('age-birth');
  var message = document.getElementById('age-message');
  var submit = document.getElementById('age-submit');
  var passed = false;                           // дата проверена — следующий клик закрывает диалог

  function alreadyAnswered() {
    try { return sessionStorage.getItem(STORAGE_KEY) === '1'; } catch (e) { return false; }
  }

  function remember() {
    try { sessionStorage.setItem(STORAGE_KEY, '1'); } catch (e) { /* хранилище недоступно */ }
  }

  function showError(text) {
    message.textContent = text;
    message.className = 'age-gate__message age-gate__message--error';
    input.classList.add('is-invalid');
    input.setAttribute('aria-invalid', 'true');
  }

  function showResult(text) {
    message.textContent = text;
    message.className = 'age-gate__message age-gate__message--ok';
    input.classList.remove('is-invalid');
    input.removeAttribute('aria-invalid');
  }

  // Esc не должен закрывать диалог: сначала нужно ввести дату
  dialog.addEventListener('cancel', function (event) { event.preventDefault(); });

  input.addEventListener('input', function () {
    passed = false;                             // дату изменили — проверяем заново
    submit.textContent = 'Проверить';
  });

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (passed) {                               // второй клик: «Войти на сайт»
      remember();
      dialog.close();
      return;
    }
    var result = validate(input.value);
    if (!result.ok) {
      showError(result.message);
      return;
    }
    var years = result.age + ' ' + pluralYears(result.age);
    if (result.adult) {
      showResult('Вам ' + years + '. Вы родились ' + result.weekday + '.');
    } else {
      showResult('Вам ' + years + '. Использование сайта возможно только с разрешения родителей.');
      global.alert('Вам ' + years + '. Для использования сайта необходимо разрешение родителей.');
    }
    passed = true;
    submit.textContent = 'Войти на сайт';
  });

  if (!alreadyAnswered()) {
    dialog.showModal();
  }
}(window));
