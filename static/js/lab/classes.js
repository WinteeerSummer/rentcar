/*
 * ЛР3 (задание 8, вариант 20): базовый класс и класс-наследник.
 * Массив объектов — сведения о сотрудниках фирмы (фамилия, имя, отчество, возраст, стаж).
 * Задача: найти самых молодых сотрудников (с наименьшим возрастом), стаж которых не менее 3 лет.
 *
 * Базовый класс Person: ФИО. Класс-наследник Worker добавляет возраст и стаж.
 * В каждом классе пять методов:
 *   1) геттер, 2) сеттер,
 *   3) метод добавления объекта с использованием компонентов формы HTML-документа,
 *   4) метод вывода на страницу всех объектов массива,
 *   5) метод вывода результата на страницу.
 * Два варианта: 1) прототипное наследование (функции-конструкторы), 2) конструкции class / extends.
 */
(function () {
  'use strict';

  var MIN_EXPERIENCE = 3;

  /** Алгоритм задачи: среди сотрудников со стажем не менее minExperience найти всех с наименьшим возрастом. */
  function findYoungest(list, minExperience) {
    var experienced = list.filter(function (worker) { return worker.experience >= minExperience; });
    if (!experienced.length) { return []; }
    var minAge = Math.min.apply(null, experienced.map(function (worker) { return worker.age; }));
    return experienced.filter(function (worker) { return worker.age === minAge; });
  }

  /* ── Общие помощники для вывода (DOM) ── */
  function clear(container) { container.innerHTML = ''; }

  function textNode(tag, text) {
    var node = document.createElement(tag);
    node.textContent = text;
    return node;
  }

  function buildTable(list, caption) {
    var table = document.createElement('table');
    table.appendChild(textNode('caption', caption));
    var head = document.createElement('tr');
    ['ФИО', 'Возраст', 'Стаж, лет'].forEach(function (title) {
      var th = textNode('th', title);
      th.scope = 'col';
      head.appendChild(th);
    });
    var thead = document.createElement('thead');
    thead.appendChild(head);
    table.appendChild(thead);
    var tbody = document.createElement('tbody');
    list.forEach(function (worker) {
      var tr = document.createElement('tr');
      tr.appendChild(textNode('td', worker.fullName));
      tr.appendChild(textNode('td', String(worker.age)));
      tr.appendChild(textNode('td', String(worker.experience)));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    return table;
  }

  /** Считывает компоненты формы. Возвращает { ok, error, values }. */
  function readForm(form) {
    var el = form.elements;
    var surname = el.surname.value.trim();
    var name = el.name.value.trim();
    var patronymic = el.patronymic.value.trim();
    var age = parseInt(el.age.value, 10);
    var experience = parseInt(el.experience.value, 10);
    if (!surname || !name) { return { ok: false, error: 'Введите фамилию и имя.' }; }
    if (!(age >= 16 && age <= 80)) { return { ok: false, error: 'Возраст — целое число от 16 до 80.' }; }
    if (!(experience >= 0 && experience <= age - 14)) { return { ok: false, error: 'Стаж — целое число от 0 до ' + (age - 14) + ' лет.' }; }
    return { ok: true, values: { surname: surname, name: name, patronymic: patronymic, age: age, experience: experience } };
  }

  /* ═════════ Вариант 1. Прототипное наследование (функции-конструкторы) ═════════ */

  // Базовый «класс»
  function PersonProto(surname, name, patronymic) {
    this._surname = surname || '';
    this._name = name || '';
    this._patronymic = patronymic || '';
  }
  // 1) геттер
  PersonProto.prototype.getFullName = function () {
    return [this._surname, this._name, this._patronymic].filter(Boolean).join(' ');
  };
  // 2) сеттер
  PersonProto.prototype.setFullName = function (surname, name, patronymic) {
    this._surname = surname;
    this._name = name;
    this._patronymic = patronymic || '';
  };
  // 3) добавление объекта из компонентов формы
  PersonProto.prototype.addFromForm = function (form, list) {
    var data = readForm(form);
    if (!data.ok) { return data; }
    this.setFullName(data.values.surname, data.values.name, data.values.patronymic);
    list.push(this);
    return data;
  };
  // 4) вывод всех объектов массива
  PersonProto.prototype.renderAll = function (list, container) {
    clear(container);
    var ul = document.createElement('ul');
    list.forEach(function (person) { ul.appendChild(textNode('li', person.getFullName())); });
    container.appendChild(ul);
  };
  // 5) вывод результата
  PersonProto.prototype.renderResult = function (container, text) {
    clear(container);
    container.appendChild(textNode('p', text));
  };

  // Класс-наследник: Worker «наследует» Person через цепочку прототипов
  function WorkerProto(surname, name, patronymic, age, experience) {
    PersonProto.call(this, surname, name, patronymic);     // вызов конструктора родителя
    this._age = age || 0;
    this._experience = experience || 0;
  }
  WorkerProto.prototype = Object.create(PersonProto.prototype);
  WorkerProto.prototype.constructor = WorkerProto;

  Object.defineProperty(WorkerProto.prototype, 'fullName', { get: function () { return this.getFullName(); } });
  Object.defineProperty(WorkerProto.prototype, 'age', { get: function () { return this._age; } });
  Object.defineProperty(WorkerProto.prototype, 'experience', { get: function () { return this._experience; } });

  // 1) геттер
  WorkerProto.prototype.getInfo = function () {
    return this.getFullName() + ', ' + this._age + ' лет, стаж ' + this._experience + ' лет';
  };
  // 2) сеттер
  WorkerProto.prototype.setWork = function (age, experience) {
    this._age = age;
    this._experience = experience;
  };
  // 3) добавление из формы (переопределение: добавляются возраст и стаж)
  WorkerProto.prototype.addFromForm = function (form, list) {
    var data = readForm(form);
    if (!data.ok) { return data; }
    this.setFullName(data.values.surname, data.values.name, data.values.patronymic);
    this.setWork(data.values.age, data.values.experience);
    list.push(this);
    return data;
  };
  // 4) вывод всех объектов (таблица)
  WorkerProto.prototype.renderAll = function (list, container) {
    clear(container);
    container.appendChild(buildTable(list, 'Все сотрудники (' + list.length + ')'));
  };
  // 5) вывод результата решения задачи
  WorkerProto.prototype.renderResult = function (container, list) {
    clear(container);
    var found = findYoungest(list, MIN_EXPERIENCE);
    if (!found.length) {
      container.appendChild(textNode('p', 'Нет сотрудников со стажем не менее ' + MIN_EXPERIENCE + ' лет.'));
      return found;
    }
    container.appendChild(buildTable(found, 'Самые молодые сотрудники со стажем от ' + MIN_EXPERIENCE + ' лет'));
    return found;
  };

  /* ═════════ Вариант 2. Конструкции class / extends ═════════ */

  class Person {
    constructor(surname, name, patronymic) {
      this._surname = surname || '';
      this._name = name || '';
      this._patronymic = patronymic || '';
    }
    // 1) геттер
    get fullName() {
      return [this._surname, this._name, this._patronymic].filter(Boolean).join(' ');
    }
    // 2) сеттер: принимает строку «Фамилия Имя Отчество»
    set fullName(value) {
      var parts = String(value).trim().split(/\s+/);
      this._surname = parts[0] || '';
      this._name = parts[1] || '';
      this._patronymic = parts[2] || '';
    }
    // 3) добавление объекта из компонентов формы
    addFromForm(form, list) {
      var data = readForm(form);
      if (!data.ok) { return data; }
      this.fullName = [data.values.surname, data.values.name, data.values.patronymic].join(' ');
      list.push(this);
      return data;
    }
    // 4) вывод всех объектов массива
    renderAll(list, container) {
      clear(container);
      var ul = document.createElement('ul');
      list.forEach(function (person) { ul.appendChild(textNode('li', person.fullName)); });
      container.appendChild(ul);
    }
    // 5) вывод результата
    renderResult(container, text) {
      clear(container);
      container.appendChild(textNode('p', text));
    }
  }

  class Worker extends Person {
    constructor(surname, name, patronymic, age, experience) {
      super(surname, name, patronymic);                    // конструктор родителя
      this._age = age || 0;
      this._experience = experience || 0;
    }
    get age() { return this._age; }
    get experience() { return this._experience; }
    // 1) геттер
    get info() {
      return this.fullName + ', ' + this._age + ' лет, стаж ' + this._experience + ' лет';
    }
    // 2) сеттер
    set work(pair) {
      this._age = pair.age;
      this._experience = pair.experience;
    }
    // 3) добавление из формы (переопределение родительского метода)
    addFromForm(form, list) {
      var data = readForm(form);
      if (!data.ok) { return data; }
      this.fullName = [data.values.surname, data.values.name, data.values.patronymic].join(' ');
      this.work = { age: data.values.age, experience: data.values.experience };
      list.push(this);
      return data;
    }
    // 4) вывод всех объектов (таблица)
    renderAll(list, container) {
      clear(container);
      container.appendChild(buildTable(list, 'Все сотрудники (' + list.length + ')'));
    }
    // 5) вывод результата решения задачи
    renderResult(container, list) {
      clear(container);
      var found = findYoungest(list, MIN_EXPERIENCE);
      if (!found.length) {
        container.appendChild(textNode('p', 'Нет сотрудников со стажем не менее ' + MIN_EXPERIENCE + ' лет.'));
        return found;
      }
      container.appendChild(buildTable(found, 'Самые молодые сотрудники со стажем от ' + MIN_EXPERIENCE + ' лет'));
      return found;
    }
  }

  /* ── Исходные данные (массив объектов) и подключение к страницам ── */
  var SAMPLE = [
    ['Иванов', 'Пётр', 'Сергеевич', 34, 10],
    ['Петрова', 'Анна', 'Ивановна', 24, 4],
    ['Сидоров', 'Олег', 'Павлович', 24, 6],
    ['Кузнецова', 'Мария', 'Андреевна', 22, 1],
    ['Орлов', 'Дмитрий', 'Игоревич', 41, 15],
    ['Волкова', 'Елена', 'Николаевна', 27, 3]
  ];

  function makeList(Ctor) {
    return SAMPLE.map(function (row) { return new Ctor(row[0], row[1], row[2], row[3], row[4]); });
  }

  function connect(panel, Ctor, list) {
    var form = panel.querySelector('[data-worker-form]');
    var listOutput = panel.querySelector('[data-output="list"]');
    var resultOutput = panel.querySelector('[data-output="result"]');
    var message = panel.querySelector('[data-output="message"]');
    var helper = new Ctor();                                // объект, у которого вызываем методы вывода

    form.addEventListener('click', function (event) {
      var action = event.target.getAttribute && event.target.getAttribute('data-action');
      if (!action) { return; }
      if (action === 'add') {
        var worker = new Ctor();
        var result = worker.addFromForm(form, list);        // объект сам считывает форму и добавляет себя в массив
        message.textContent = result.ok ? 'Сотрудник добавлен: ' + worker.fullName + '.' : result.error;
        message.classList.toggle('worker-form__message--error', !result.ok);
        if (result.ok) {
          form.reset();
          helper.renderAll(list, listOutput);
        }
      } else if (action === 'all') {
        helper.renderAll(list, listOutput);
      } else if (action === 'result') {
        helper.renderResult(resultOutput, list);
      }
    });
    helper.renderAll(list, listOutput);
  }

  var protoPanel = document.querySelector('[data-worker-panel="prototype"]');
  var classPanel = document.querySelector('[data-worker-panel="class"]');
  if (protoPanel) { connect(protoPanel, WorkerProto, makeList(WorkerProto)); }
  if (classPanel) { connect(classPanel, Worker, makeList(Worker)); }

  window.LabClasses = { findYoungest: findYoungest, PersonProto: PersonProto, WorkerProto: WorkerProto, Person: Person, Worker: Worker };
}());
