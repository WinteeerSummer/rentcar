/*
 * ЛР3 (задание 3): таблица сотрудников. Класс StaffTable.
 *
 *  - данные загружаются с сервера: fetch(/contacts/api/employees/) → JSON;
 *  - сортировка по столбцам: 1-й клик — по возрастанию, 2-й — по убыванию; направление показано стрелкой и текстом;
 *  - клиентская пагинация: по 3 строки на странице, кнопки «назад / номера / вперёд»;
 *  - фильтрация: строки, где нет введённой подстроки, скрываются; срабатывает по кнопке «Найти»;
 *  - клик по строке: значения полей выводятся в блоке под таблицей;
 *  - кнопка «Добавить» открывает форму; URL и телефон проверяются, поле с ошибкой подсвечивается;
 *  - «Добавить в таблицу»: сотрудник отправляется на сервер (POST), затем попадает в массив и таблица перерисовывается;
 *  - чекбоксы: выбранные id хранятся в Set (и в sessionStorage), поэтому выбор не теряется при смене страницы таблицы;
 *  - «Премировать»: под таблицей формируется текст с фамилиями выбранных сотрудников;
 *  - на время операций показывается прелоадер (Preloader.run из preloader.js).
 */
(function (global) {
  'use strict';

  /* ── Проверки значений формы (те же правила проверяет и сервер: pages/api.py) ── */

  // URL: начинается с http:// или https:// и заканчивается на .php или .html
  var URL_RE = /^https?:\/\/\S+\.(php|html)$/i;

  // Телефон: +375 (29) 111-22-33, +375 29 111 22 33, 80291112233, 8 (029) 1112233; коды 25, 29, 33, 44
  var CODE = '(?:25|29|33|44)';
  var PHONE_RE = new RegExp(
    '^(?:\\+375[\\s-]?\\(?' + CODE + '\\)?|8[\\s-]?\\(?0[\\s-]?' + CODE + '\\)?)' +
    '[\\s-]?\\d{3}[\\s-]?\\d{2}[\\s-]?\\d{2}$'
  );

  var EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  var NAME_PART_RE = /^[A-Za-zА-Яа-яЁё]+(?:-[A-Za-zА-Яа-яЁё]+)?$/;

  function isValidUrl(value) {
    return URL_RE.test(String(value).trim());
  }

  /** Возвращает телефон в виде +375 (29) 111-22-33 или null, если номер невалиден. */
  function normalizePhone(value) {
    var text = String(value).trim();
    if (!PHONE_RE.test(text)) { return null; }
    var digits = text.replace(/\D/g, '').slice(-9);          // 9 цифр без кода страны
    return '+375 (' + digits.slice(0, 2) + ') ' + digits.slice(2, 5) + '-' + digits.slice(5, 7) + '-' + digits.slice(7);
  }

  function isValidName(value) {
    var parts = String(value).trim().split(/\s+/);
    return parts.length >= 2 && parts.length <= 3 && parts.every(function (part) { return NAME_PART_RE.test(part); });
  }

  function isValidEmail(value) {
    return EMAIL_RE.test(String(value).trim());
  }

  /* ── Класс таблицы ── */

  var STORAGE_KEY = 'rentcar-staff-selected';

  class StaffTable {
    constructor(root) {
      this.root = root;
      this.listUrl = root.getAttribute('data-api-list');
      this.addUrl = root.getAttribute('data-api-add');
      this.pageSize = parseInt(root.getAttribute('data-page-size'), 10) || 3;

      this.employees = [];              // все сотрудники (массив объектов)
      this.visible = [];                // после фильтрации и сортировки
      this.query = '';
      this.sort = { key: null, direction: 1 };   // direction: 1 — по возрастанию, -1 — по убыванию
      this.page = 1;
      this.selected = this.loadSelected();       // Set с id отмеченных сотрудников

      this.tbody = root.querySelector('tbody');
      this.pager = root.querySelector('#staff-pager');
      this.details = root.querySelector('#staff-details');
      this.sortInfo = root.querySelector('#staff-sort-info');
      this.bonusText = root.querySelector('#staff-bonus-text');
      this.sortButtons = root.querySelectorAll('.sort-btn');

      this.bind();
      this.form = new StaffForm(root.querySelector('#staff-add-form'), this);
      this.load();
    }

    /* — выбранные чекбоксы: Set id-шников, сохраняется в sessionStorage — */
    loadSelected() {
      try {
        var saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || '[]');
        return new Set(saved);
      } catch (e) {
        return new Set();
      }
    }

    saveSelected() {
      try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(this.selected))); } catch (e) { /* ничего */ }
    }

    bind() {
      // сортировка: клик по названию столбца
      this.sortButtons.forEach((button) => {
        button.addEventListener('click', () => this.sortBy(button.getAttribute('data-sort')));
      });

      // фильтр: перефильтрация только по нажатию «Найти»
      this.root.querySelector('#staff-filter').addEventListener('submit', (event) => {
        event.preventDefault();
        this.query = this.root.querySelector('#staff-query').value.trim().toLowerCase();
        this.page = 1;
        this.refresh();
      });

      // открыть / закрыть форму добавления
      var toggle = this.root.querySelector('#staff-add-toggle');
      var formElement = this.root.querySelector('#staff-add-form');
      toggle.addEventListener('click', () => {
        formElement.hidden = !formElement.hidden;
        toggle.setAttribute('aria-expanded', String(!formElement.hidden));
      });

      // премирование
      this.root.querySelector('#staff-bonus').addEventListener('click', () => this.giveBonus());

      // делегирование событий: один обработчик на tbody для чекбоксов и кликов по строкам
      this.tbody.addEventListener('change', (event) => {
        var box = event.target;
        if (box.matches('input[type="checkbox"]')) {
          var id = Number(box.getAttribute('data-id'));
          if (box.checked) { this.selected.add(id); } else { this.selected.delete(id); }
          this.saveSelected();
        }
      });
      this.tbody.addEventListener('click', (event) => {
        if (event.target.closest('input, a, button')) { return; }
        var row = event.target.closest('tr[data-id]');
        if (row) { this.showDetails(Number(row.getAttribute('data-id'))); }
      });
      this.tbody.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' && event.target.matches('tr[data-id]')) {
          this.showDetails(Number(event.target.getAttribute('data-id')));
        }
      });
    }

    /* — загрузка данных с сервера — */
    load() {
      return global.Preloader.run(() => {
        return fetch(this.listUrl, { headers: { 'Accept': 'application/json' }, credentials: 'same-origin' })
          .then((response) => {
            if (!response.ok) { throw new Error('HTTP ' + response.status); }
            return response.json();
          });
      }).then((data) => {
        this.employees = data.employees;
        this.refresh();
      }).catch(() => {
        this.tbody.innerHTML = '<tr><td colspan="7">Не удалось загрузить сотрудников с сервера.</td></tr>';
      });
    }

    /* — сортировка — */
    sortBy(key) {
      if (this.sort.key === key) {
        this.sort.direction = -this.sort.direction;      // повторный клик — меняем направление
      } else {
        this.sort = { key: key, direction: 1 };
      }
      this.page = 1;
      global.Preloader.run(() => { this.refresh(); }, 250);
    }

    /** Сравнение двух значений: числа — как числа, всё остальное — как строки. */
    compare(a, b) {
      var key = this.sort.key;
      var result;
      if (key === 'id') {
        result = a.id - b.id;                            // числовое сравнение
      } else {
        result = String(a[key]).localeCompare(String(b[key]), 'ru');   // строковое сравнение
      }
      return result * this.sort.direction;
    }

    /** Фильтрация + сортировка → this.visible, затем перерисовка. */
    refresh() {
      var query = this.query;
      this.visible = this.employees.filter((employee) => {
        if (!query) { return true; }
        var text = [employee.id, employee.full_name, employee.description, employee.phone, employee.email].join(' ').toLowerCase();
        return text.indexOf(query) !== -1;
      });
      if (this.sort.key) {
        this.visible.sort((a, b) => this.compare(a, b));
      }
      var pages = this.pageCount();
      if (this.page > pages) { this.page = pages; }
      this.renderHead();
      this.renderBody();
      this.renderPager();
    }

    pageCount() {
      return Math.max(1, Math.ceil(this.visible.length / this.pageSize));
    }

    /* — отрисовка — */
    renderHead() {
      var labels = { id: '№', full_name: 'ФИО', description: 'Описание работ', phone: 'Телефон', email: 'Почта' };
      this.sortButtons.forEach((button) => {
        var key = button.getAttribute('data-sort');
        var th = button.parentNode;
        if (key === this.sort.key) {
          button.textContent = labels[key] + (this.sort.direction === 1 ? ' ▲' : ' ▼');
          th.setAttribute('aria-sort', this.sort.direction === 1 ? 'ascending' : 'descending');
        } else {
          button.textContent = labels[key];
          th.removeAttribute('aria-sort');
        }
      });
      if (this.sort.key) {
        this.sortInfo.textContent = 'Сортировка: «' + labels[this.sort.key] + '» ' +
          (this.sort.direction === 1 ? '▲ по возрастанию.' : '▼ по убыванию.');
      }
    }

    renderBody() {
      this.tbody.innerHTML = '';                         // очищаем тело таблицы
      var start = (this.page - 1) * this.pageSize;
      var rows = this.visible.slice(start, start + this.pageSize);

      if (rows.length === 0) {
        this.tbody.innerHTML = '<tr><td colspan="7">Сотрудники не найдены.</td></tr>';
        return;
      }
      rows.forEach((employee) => { this.tbody.appendChild(this.createRow(employee)); });
    }

    /** Создаёт строку таблицы: createElement → заполнение → (вызывающий) appendChild. */
    createRow(employee) {
      var tr = document.createElement('tr');
      tr.setAttribute('data-id', employee.id);
      tr.tabIndex = 0;

      var checkCell = document.createElement('td');
      var box = document.createElement('input');
      box.type = 'checkbox';
      box.setAttribute('data-id', employee.id);
      box.setAttribute('aria-label', 'Выбрать: ' + employee.full_name);
      box.checked = this.selected.has(employee.id);      // выбор восстанавливается из Set
      checkCell.appendChild(box);
      tr.appendChild(checkCell);

      tr.appendChild(this.cell(String(employee.id), 'num'));
      tr.appendChild(this.photoCell(employee));
      tr.appendChild(this.cell(employee.full_name));
      tr.appendChild(this.cell(employee.description));
      tr.appendChild(this.cell(employee.phone));
      tr.appendChild(this.cell(employee.email));
      return tr;
    }

    cell(text, className) {
      var td = document.createElement('td');
      td.textContent = text;                             // textContent — безопасно: HTML из данных не разбирается
      if (className) { td.className = className; }
      return td;
    }

    photoCell(employee) {
      var td = document.createElement('td');
      var initials = ((employee.full_name || '?').trim().charAt(0) || '?').toUpperCase();
      function placeholder() {
        var span = document.createElement('span');
        span.className = 'staff-avatar';
        span.textContent = initials;
        return span;
      }
      if (!employee.photo) {
        td.appendChild(placeholder());
        return td;
      }
      var img = document.createElement('img');
      img.src = employee.photo;
      img.alt = 'Фото: ' + employee.full_name;
      img.width = 48;
      img.height = 48;
      img.loading = 'lazy';
      img.addEventListener('error', () => { img.replaceWith(placeholder()); });   // ссылка не открылась — буква-заглушка
      td.appendChild(img);
      return td;
    }

    renderPager() {
      var pages = this.pageCount();
      this.pager.innerHTML = '';
      var make = (label, page, disabled, current) => {
        var button = document.createElement('button');
        button.type = 'button';
        button.textContent = label;
        button.disabled = !!disabled;
        if (current) { button.setAttribute('aria-current', 'page'); }
        button.addEventListener('click', () => this.goTo(page));
        this.pager.appendChild(button);
      };
      make('← Назад', this.page - 1, this.page === 1);
      for (var p = 1; p <= pages; p += 1) { make(String(p), p, false, p === this.page); }
      make('Вперёд →', this.page + 1, this.page === pages);
      var info = document.createElement('span');
      info.textContent = 'Страница ' + this.page + ' из ' + pages + ' (всего: ' + this.visible.length + ')';
      this.pager.appendChild(info);
    }

    goTo(page) {
      this.page = Math.min(Math.max(1, page), this.pageCount());
      global.Preloader.run(() => { this.renderBody(); this.renderPager(); }, 250);
    }

    /* — блок «Данные сотрудника» под таблицей — */
    showDetails(id) {
      var employee = this.employees.find((item) => item.id === id);
      if (!employee) { return; }
      this.details.innerHTML = '';
      var title = document.createElement('h3');
      title.textContent = 'Данные сотрудника';
      var list = document.createElement('dl');
      [
        ['№', employee.id],
        ['ФИО', employee.full_name],
        ['Описание работ', employee.description],
        ['Телефон', employee.phone],
        ['Почта', employee.email],
        ['Фото', employee.photo || 'нет']
      ].forEach((pair) => {
        var dt = document.createElement('dt');
        dt.textContent = pair[0];
        var dd = document.createElement('dd');
        dd.textContent = pair[1] === '' ? '—' : pair[1];
        list.appendChild(dt);
        list.appendChild(dd);
      });
      this.details.appendChild(title);
      this.details.appendChild(list);
    }

    /* — премирование — */
    giveBonus() {
      var chosen = this.employees.filter((employee) => this.selected.has(employee.id));
      global.Preloader.run(() => {
        if (chosen.length === 0) {
          this.bonusText.textContent = 'Отметьте сотрудников чекбоксами, чтобы премировать их.';
          return;
        }
        var surnames = chosen.map((employee) => employee.last_name).join(', ');
        this.bonusText.textContent = 'Приказ о премировании: премию за хорошую работу получают сотрудники — ' +
          surnames + '. Поздравляем!';
      }, 300);
    }

    /** Добавление нового сотрудника: push в массив и перерисовка таблицы. */
    addEmployee(employee) {
      this.employees.push(employee);                                   // 1. добавляем объект в массив
      this.query = '';
      this.root.querySelector('#staff-query').value = '';
      this.page = Math.ceil(this.employees.length / this.pageSize);    // 2. открываем последнюю страницу
      this.refresh();                                                  // 3. перерисовываем таблицу
    }
  }

  /* ── Форма добавления сотрудника ── */
  class StaffForm {
    constructor(form, table) {
      this.form = form;
      this.table = table;
      this.csrf = form.querySelector('input[name="csrfmiddlewaretoken"]');
      this.submit = form.querySelector('#staff-add-submit');
      this.message = form.querySelector('#staff-form-message');
      this.fields = {
        full_name: form.querySelector('#new-name'),
        photo_url: form.querySelector('#new-photo'),
        description: form.querySelector('#new-description'),
        phone: form.querySelector('#new-phone'),
        email: form.querySelector('#new-email')
      };
      // проверка срабатывает при каждом вводе (событие input)
      Object.keys(this.fields).forEach((name) => {
        this.fields[name].addEventListener('input', () => this.validate());
      });
      form.addEventListener('submit', (event) => {
        event.preventDefault();
        this.send();
      });
    }

    /**
     * Проверяет поля. Значения URL и телефона передаются в функции проверки, результат выводится
     * надписью под формой; невалидное поле выделяется красной границей и розовым фоном (класс is-invalid).
     * Возвращает true, если все поля заполнены и верны.
     */
    validate() {
      var values = this.values();
      var checks = {
        full_name: { ok: isValidName(values.full_name), text: 'ФИО: введите фамилию, имя и (по желанию) отчество.' },
        photo_url: { ok: isValidUrl(values.photo_url), text: 'URL: должен начинаться с http:// или https:// и заканчиваться на .php или .html.' },
        description: { ok: values.description.length > 0, text: 'Описание работ: заполните поле.' },
        phone: { ok: normalizePhone(values.phone) !== null, text: 'Телефон: например 80291112233, 8 (029) 1112233 или +375 (29) 111-22-33.' },
        email: { ok: isValidEmail(values.email), text: 'Почта: введите адрес вида name@example.com.' }
      };
      var allOk = true;
      var problems = [];
      Object.keys(checks).forEach((name) => {
        var field = this.fields[name];
        var touched = field.value.length > 0;
        field.classList.toggle('is-invalid', touched && !checks[name].ok);
        field.setAttribute('aria-invalid', touched && !checks[name].ok ? 'true' : 'false');
        if (!checks[name].ok) {
          allOk = false;
          if (touched) { problems.push(checks[name].text); }
        }
      });
      var urlText = values.photo_url ? (checks.photo_url.ok ? 'URL корректен. ' : 'URL некорректен. ') : '';
      var phoneText = values.phone ? (checks.phone.ok ? 'Телефон корректен. ' : 'Телефон некорректен. ') : '';
      this.message.textContent = (urlText + phoneText + problems.join(' ')).trim();
      this.message.classList.toggle('staff__message--error', problems.length > 0);
      this.submit.disabled = !allOk;                     // кнопка активна после заполнения всех полей
      return allOk;
    }

    values() {
      var result = {};
      Object.keys(this.fields).forEach((name) => { result[name] = this.fields[name].value.trim(); });
      return result;
    }

    send() {
      if (!this.validate()) { return; }
      var values = this.values();
      var payload = {
        full_name: values.full_name.replace(/\s+/g, ' '),
        photo_url: values.photo_url,
        description: values.description,
        phone: normalizePhone(values.phone),
        email: values.email
      };

      global.Preloader.run(() => {
        return fetch(this.table.addUrl, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.csrf ? this.csrf.value : '' },
          credentials: 'same-origin',
          body: JSON.stringify(payload)
        }).then((response) => response.json().then((data) => ({ status: response.status, data: data })));
      }).then((result) => {
        if (result.status === 201 && result.data.ok) {
          this.table.addEmployee(result.data.employee);         // строка пришла из базы данных
          this.reset('Сотрудник добавлен в таблицу и сохранён в базе данных.');
        } else if (result.status === 403) {
          this.addLocally(payload);                              // сохранять в базу могут только сотрудники сайта
        } else {
          var errors = result.data.errors ? Object.keys(result.data.errors).map((k) => result.data.errors[k]) : [];
          this.message.textContent = errors.join(' ') || 'Сервер не принял данные.';
          this.message.classList.add('staff__message--error');
        }
      }).catch(() => { this.addLocally(payload); });
    }

    /** Сервер не сохранил запись (нет прав или нет связи): добавляем строку только в таблицу на странице. */
    addLocally(payload) {
      var maxId = this.table.employees.reduce((max, item) => Math.max(max, item.id), 0);
      var parts = payload.full_name.split(' ');
      this.table.addEmployee({
        id: maxId + 1,
        last_name: parts[0],
        full_name: payload.full_name,
        description: payload.description,
        phone: payload.phone,
        email: payload.email,
        photo: payload.photo_url
      });
      this.reset('Сотрудник добавлен только в таблицу на странице. Чтобы сохранить его в базе, войдите как сотрудник сайта.');
    }

    reset(text) {
      this.form.reset();
      Object.keys(this.fields).forEach((name) => {
        this.fields[name].classList.remove('is-invalid');
        this.fields[name].setAttribute('aria-invalid', 'false');
      });
      this.submit.disabled = true;
      this.message.textContent = text;
      this.message.classList.remove('staff__message--error');
    }
  }

  global.StaffTable = StaffTable;
  global.StaffChecks = { isValidUrl: isValidUrl, normalizePhone: normalizePhone, isValidName: isValidName, isValidEmail: isValidEmail };

  document.querySelectorAll('[data-staff-table]').forEach(function (root) {
    root.staffTable = new StaffTable(root);
  });
}(window));
