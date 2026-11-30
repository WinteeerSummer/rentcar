/*
 * ЛР3 (задание 9): дополнительные API браузера.
 *  1) Battery Status API  — navigator.getBattery()
 *  2) Geolocation API     — navigator.geolocation.getCurrentPosition()
 *  3) Speech Synthesis API — window.speechSynthesis + SpeechSynthesisUtterance
 * Если API не поддерживается браузером, выводится сообщение (проверка «наличия возможности»).
 */
(function () {
  'use strict';

  function $(id) { return document.getElementById(id); }

  /* 1. Батарея */
  var batteryButton = $('api-battery');
  if (batteryButton) {
    batteryButton.addEventListener('click', function () {
      var out = $('api-battery-out');
      if (typeof navigator.getBattery !== 'function') {
        out.textContent = 'Battery Status API не поддерживается этим браузером (например, Firefox и Safari).';
        return;
      }
      navigator.getBattery().then(function (battery) {
        function show() {
          out.textContent = 'Заряд: ' + Math.round(battery.level * 100) + '%, ' +
            (battery.charging ? 'устройство заряжается' : 'работает от батареи') + '.';
        }
        show();
        battery.addEventListener('levelchange', show);
        battery.addEventListener('chargingchange', show);
      }).catch(function () { out.textContent = 'Не удалось получить данные о батарее.'; });
    });
  }

  /* 2. Геолокация */
  var geoButton = $('api-geo');
  if (geoButton) {
    geoButton.addEventListener('click', function () {
      var out = $('api-geo-out');
      if (!('geolocation' in navigator)) {
        out.textContent = 'Geolocation API не поддерживается этим браузером.';
        return;
      }
      out.textContent = 'Определяем местоположение…';
      navigator.geolocation.getCurrentPosition(function (position) {
        out.textContent = 'Широта: ' + position.coords.latitude.toFixed(4) +
          ', долгота: ' + position.coords.longitude.toFixed(4) +
          ' (точность ≈ ' + Math.round(position.coords.accuracy) + ' м).';
      }, function (error) {
        out.textContent = error.code === 1 ? 'Доступ к местоположению запрещён пользователем.' : 'Не удалось определить местоположение.';
      }, { timeout: 10000 });
    });
  }

  /* 3. Синтез речи */
  var speechButton = $('api-speech');
  if (speechButton) {
    speechButton.addEventListener('click', function () {
      var out = $('api-speech-out');
      if (!('speechSynthesis' in window)) {
        out.textContent = 'Speech Synthesis API не поддерживается этим браузером.';
        return;
      }
      var text = $('api-speech-text').value.trim();
      if (!text) { out.textContent = 'Введите текст.'; return; }
      window.speechSynthesis.cancel();
      var utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'ru-RU';
      utterance.onend = function () { out.textContent = 'Озвучивание завершено.'; };
      utterance.onerror = function () { out.textContent = 'Ошибка синтеза речи.'; };
      out.textContent = 'Озвучиваем…';
      window.speechSynthesis.speak(utterance);
    });
  }
}());
