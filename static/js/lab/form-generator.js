/*
 * ЛР3 (задание 4, вариант 20): генерация элемента формы <input type="date">.
 *
 * Флажок «Сгенерировать элемент формы» создаёт на странице форму с полем даты и полями для
 * интерактивной установки его атрибутов: name, min, max, value, required, readonly.
 * Поля настройки создаются одновременно с элементом. Можно добавить множество элементов
 * и удалить любой из них. Состояние хранится в localStorage — после обновления страницы элементы остаются.
 * Проверка значения выполняется средствами формы (constraint validation): validity.valueMissing,
 * validity.rangeUnderflow, validity.rangeOverflow; сообщение выводится под полем.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'rentcar-generated-date-fields';
  var container = document.getElementById('gen-container');
  var toggle = document.getElementById('gen-toggle');
  var addButton = document.getElementById('gen-add');
  if (!container || !toggle || !addButton) { return; }

  var counter = 0;                                   // для уникальных id генерируемых элементов

  /** Короткий помощник: создаёт элемент, задаёт свойства и добавляет дочерние узлы. */
  function create(tag, props, children) {
    var node = document.createElement(tag);          // 1. createElement — создаём элемент
    Object.keys(props || {}).forEach(function (key) { node[key] = props[key]; });
    (children || []).forEach(function (child) { node.appendChild(child); });
    return node;
  }

  function labeled(id, text, input) {
    return create('div', { className: 'form-group' }, [create('label', { htmlFor: id, textContent: text }), input]);
  }

  /** Сообщение о валидности значения по состоянию ограничений поля. */
  function describe(input) {
    if (input.readOnly) {
      return { ok: true, text: 'Поле только для чтения (readonly): значение не проверяется и не изменяется.' };
    }
    var v = input.validity;
    if (v.badInput) { return { ok: false, text: 'Введена неверная дата.' }; }
    if (v.valueMissing) { return { ok: false, text: 'Поле обязательно (required): выберите дату.' }; }
    if (v.rangeUnderflow) { return { ok: false, text: 'Дата раньше допустимой: минимум (min) — ' + input.min + '.' }; }
    if (v.rangeOverflow) { return { ok: false, text: 'Дата позже допустимой: максимум (max) — ' + input.max + '.' }; }
    if (input.min && input.max && input.min > input.max) {
      return { ok: false, text: 'Минимальная дата (min) позже максимальной (max): проверьте настройки.' };
    }
    return { ok: true, text: input.value ? 'Значение допустимо: ' + input.value + '.' : 'Значение не выбрано (поле необязательное).' };
  }

  function setAttr(input, name, value) {
    if (value) { input.setAttribute(name, value); } else { input.removeAttribute(name); }
  }

  /** Собирает один сгенерированный блок. config — значения настроек. */
  function createBlock(config) {
    counter += 1;
    var id = 'gen-' + counter;

    // Генерируемый элемент формы
    var date = create('input', { type: 'date', id: id + '-date' });

    // Поля настройки атрибутов (генерируются одновременно с элементом)
    var name = create('input', { type: 'text', id: id + '-name', value: config.name || '' });
    var min = create('input', { type: 'date', id: id + '-min', value: config.min || '' });
    var max = create('input', { type: 'date', id: id + '-max', value: config.max || '' });
    var value = create('input', { type: 'date', id: id + '-value', value: config.value || '' });
    var required = create('input', { type: 'checkbox', id: id + '-required', checked: !!config.required });
    var readonly = create('input', { type: 'checkbox', id: id + '-readonly', checked: !!config.readonly });
    var message = create('p', { className: 'gen__message', id: id + '-message' });
    message.setAttribute('role', 'status');
    message.setAttribute('aria-live', 'polite');

    var removeButton = create('button', { type: 'button', className: 'btn btn--danger btn--small', textContent: 'Удалить элемент' });
    var checkButton = create('button', { type: 'button', className: 'btn btn--small', textContent: 'Проверить значение' });

    var block = create('form', { className: 'gen', id: id }, [
      create('h3', { textContent: 'Элемент формы № ' + counter }),
      labeled(id + '-date', 'Сгенерированное поле даты', date),
      create('fieldset', {}, [
        create('legend', { textContent: 'Атрибуты элемента' }),
        labeled(id + '-name', 'name', name),
        labeled(id + '-min', 'min', min),
        labeled(id + '-max', 'max', max),
        labeled(id + '-value', 'value (значение по умолчанию)', value),
        create('div', { className: 'form-group form-group--check' }, [required, create('label', { htmlFor: id + '-required', textContent: 'required (обязательное)' })]),
        create('div', { className: 'form-group form-group--check' }, [readonly, create('label', { htmlFor: id + '-readonly', textContent: 'readonly (только чтение)' })])
      ]),
      message,
      create('div', { className: 'gen__buttons' }, [checkButton, removeButton])
    ]);
    block.noValidate = true;

    /** Переносит настройки на генерируемый элемент (атрибуты видны в инспекторе браузера). */
    function applyAttributes() {
      setAttr(date, 'name', name.value.trim());
      setAttr(date, 'min', min.value);
      setAttr(date, 'max', max.value);
      date.required = required.checked;
      date.readOnly = readonly.checked;
      if (date.getAttribute('value') !== value.value) {
        setAttr(date, 'value', value.value);
        date.value = value.value;
      }
      showMessage();
      save();
    }

    function showMessage() {
      var result = describe(date);
      message.textContent = result.text;
      message.classList.toggle('gen__message--error', !result.ok);
      date.classList.toggle('is-invalid', !result.ok);
      date.setAttribute('aria-invalid', String(!result.ok));
    }

    [name, min, max, value, required, readonly].forEach(function (control) {
      control.addEventListener('input', applyAttributes);
      control.addEventListener('change', applyAttributes);
    });
    date.addEventListener('input', showMessage);
    date.addEventListener('change', showMessage);
    checkButton.addEventListener('click', showMessage);
    removeButton.addEventListener('click', function () {
      block.remove();                                 // удаление выбранного элемента со страницы
      save();
      if (!container.children.length) { toggle.checked = false; addButton.hidden = true; }
    });

    block.getConfig = function () {
      return { name: name.value, min: min.value, max: max.value, value: value.value, required: required.checked, readonly: readonly.checked };
    };

    container.appendChild(block);                     // 2. appendChild — без этого элемент не появится на странице
    applyAttributes();
    return block;
  }

  function save() {
    var configs = Array.prototype.map.call(container.children, function (block) { return block.getConfig(); });
    try {
      if (configs.length) { localStorage.setItem(STORAGE_KEY, JSON.stringify(configs)); } else { localStorage.removeItem(STORAGE_KEY); }
    } catch (e) { /* хранилище недоступно */ }
  }

  function restore() {
    try {
      var saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (!Array.isArray(saved) || !saved.length) { return; }
      saved.forEach(createBlock);
      toggle.checked = true;
      addButton.hidden = false;
    } catch (e) { /* повреждённые данные игнорируем */ }
  }

  var DEFAULT_CONFIG = { name: 'birthday', min: '2000-01-01', max: '2030-12-31', value: '', required: true, readonly: false };

  toggle.addEventListener('change', function () {
    if (toggle.checked) {
      createBlock(DEFAULT_CONFIG);
      addButton.hidden = false;
    } else {
      container.innerHTML = '';                       // флажок снят — все сгенерированные элементы убираются
      addButton.hidden = true;
      save();
    }
  });

  addButton.addEventListener('click', function () { createBlock(DEFAULT_CONFIG); });

  restore();
}());
