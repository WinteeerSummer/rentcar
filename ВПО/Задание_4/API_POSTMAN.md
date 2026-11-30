# Тестирование API (Postman)

Файлы: [`qa/postman/rentcar.postman_collection.json`](../../qa/postman/rentcar.postman_collection.json) (коллекция), `rentcar.postman_environment.json` (окружение, переменная `base_url`),
[`qa/postman/spec.py`](../../qa/postman/spec.py) (единый источник запросов и проверок), `build_collection.py` (генерация JSON), `replay.py` (тот же набор на Python, без Postman).
Копии коллекции и окружения для импорта — в `ВПО/Задание_4/postman/` (там же отчёт прогона `api_report.md`).

## Как запустить
1. Запустить сервер: `python manage.py runserver` (БД с сидом: `python qa/tools/seed_qa.py`).
2. Postman → Import → коллекция и окружение → выбрать окружение «RentCar local».
3. Run collection → порядок по умолчанию, **Run**; отчёт: Export Results. В консоли: `newman run rentcar.postman_collection.json -e rentcar.postman_environment.json -r cli,html`.
Аутентификация в приложении сессионная (cookie), токена в теле ответа на логин нет: вход выполняется запросом, cookie сессии Postman подставляет сам, а роль передаваемого токена играет CSRF-токен, который берётся из ответа и подставляется в следующие запросы.

## Особенности реализации
- **Связывание запросов (chaining):** значения из ответов сохраняются в переменные коллекции — токен CSRF (`csrf`), идентификаторы созданных
  объектов (`rental_id`, `new_id`), дата `today`; следующие запросы подставляют `{{csrf}}`, `{{rental_id}}` (примеры: [`qa/postman/spec.py:10`](../../qa/postman/spec.py#L10), `:11`).
- **Окружение:** `base_url` вынесен в environment — один набор для любого стенда.
- **Позитивные и негативные:** 200/302 для корректных данных; 400/403/404/405 и редирект на вход для неверных. Проверяются код ответа,
  заголовки (`Location`), тело (нет `Traceback`) и время отклика.
- **Права доступа:** запросы без CSRF-токена (403), обычным пользователем на страницы сотрудника (403), чужая карточка клиента (IDOR).

## Покрытие эндпоинтов вариантов использования
| Вариант использования | Эндпоинты | Запросы коллекции |
|---|---|---|
| UR-01 Каталог | `/cars/`, `/cars/?q=`, `/cars/<id>/`, несуществующие адреса | API-02…API-08 |
| UR-02 Корзина и оплата | `/cart/`, `/cart/add/`, `/cart/promo/`, `/cart/payment/`, `/cart/clear/` | API-10, API-12, API-13, API-16…API-22 |
| UR-03 Прокат со страницы автомобиля, «Мои прокаты» | `/cars/<id>/rent/`, `/cars/my/` | API-09, API-43…API-46 |
| UR-04 Регистрация, вход, выход | `/users/register/`, `/users/login/`, `/users/profile/`, `/users/logout/` | API-14, API-15, API-27, API-28, API-40…API-42, API-47 |
| UR-05 Управление прокатами | `/cars/staff/rentals/`, `/cars/staff/rentals/<id>/status/`, `/cars/staff/clients/<id>/` | API-23…API-25, API-29…API-31 |
| JSON API сотрудников (страница «Контакты») | `/contacts/api/employees/`, `/contacts/api/employees/add/` | API-05, API-11, API-32…API-34 |

## Результат прогона (`replay.py`, сервер `gunicorn`, DEBUG=False)
Запросов: **47**, проверок: **95**, успешных: **92**, неуспешных: **3**. Все неуспешные проверки относятся к
разделу «Известные дефекты» (API-36 — DEF-01, API-38 — DEF-07, API-39 — DEF-08): коллекция там **специально красная**, т.к. фиксирует, что требование не выполнено.
Остальные 44 запросов — зелёные.

### 00 Подготовка

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------|-----------------|---------|---------|---------|
| API-01 | GET /users/login/ — страница входа и CSRF-cookie | GET /users/login/ | 200 | 7 | PASS |

### 01 Каталог (гость, позитивные)

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------------|----------------------------|---------|---------|---------|
| API-02 | GET /cars/ — каталог открыт без авторизации | GET /cars/ | 200 | 10 | PASS |
| API-03 | GET /cars/?q=audi — поиск | GET /cars/?q=audi | 200 | 13 | PASS |
| API-04 | GET /cars/{{car_id}}/ — карточка автомобиля | GET /cars/1/ | 200 | 265 | PASS |
| API-05 | GET /contacts/api/employees/ — JSON-список сотрудников | GET /contacts/api/employees/ | 200 | 3 | PASS |

### 02 Негативные (без авторизации)

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|-------------------------------------------------------|---------------------------------|---------|---------|---------|
| API-06 | GET /cars/?page=999 — несуществующая страница -> 404 | GET /cars/?page=999 | 404 | 4 | PASS |
| API-07 | GET /cars/999999/ — несуществующий автомобиль -> 404 | GET /cars/999999/ | 404 | 6 | PASS |
| API-08 | GET /несуществующий/ — ручки нет -> 404 | GET /no/such/endpoint/ | 404 | 2 | PASS |
| API-09 | GET /cars/my/ без входа -> 302 на /users/login/ | GET /cars/my/ | 302 | 2 | PASS |
| API-10 | GET /cart/payment/ без входа -> 302 на вход | GET /cart/payment/ | 302 | 1 | PASS |
| API-11 | POST /contacts/api/employees/add/ без входа -> 403 JSON | POST /contacts/api/employees/add/ | 403 | 1 | PASS |
| API-12 | POST /cart/clear/ без CSRF-токена -> 403 | POST /cart/clear/ | 403 | 3 | PASS |
| API-13 | GET /cart/add/{{car_id}}/ — метод не разрешён -> 405 | GET /cart/add/1/ | 405 | 1 | PASS |

### 03 Вход клиента

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------------|------------------|---------|---------|---------|
| API-14 | POST /users/login/ неверный пароль -> 200 с сообщением | POST /users/login/ | 200 | 162 | PASS |
| API-15 | POST /users/login/ верные данные -> 302 на главную | POST /users/login/ | 302 | 176 | PASS |

### 04 Корзина, промокод, оплата (клиент)

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|---------------------------------------------------------|-------------------|---------|---------|---------|
| API-16 | POST /cart/add/{{car_id}}/ — добавить в корзину | POST /cart/add/1/ | 302 | 8 | PASS |
| API-17 | GET /cart/ — автомобиль в корзине | GET /cart/ | 200 | 12 | PASS |
| API-18 | POST /cart/promo/ просроченный код | POST /cart/promo/ | 200 | 16 | PASS |
| API-19 | POST /cart/promo/ действующий код QA10 | POST /cart/promo/ | 200 | 17 | PASS |
| API-20 | POST /cart/payment/ неверный номер карты -> 200 с ошибкой | POST /cart/payment/ | 200 | 14 | PASS |
| API-21 | POST /cart/payment/ верные данные -> 302 на «Мои прокаты» | POST /cart/payment/ | 302 | 12 | PASS |
| API-22 | GET /cars/my/ — оформленный прокат со статусом «Активен» | GET /cars/my/ | 200 | 9 | PASS |

### 05 Права доступа и IDOR (клиент)

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------------------|----------------------------------|---------|---------|---------|
| API-23 | GET /cars/staff/rentals/ обычным пользователем -> 403 | GET /cars/staff/rentals/ | 403 | 4 | PASS |
| API-24 | GET /cars/staff/clients/1/ (чужая карточка, подмена id) -> 403 | GET /cars/staff/clients/1/ | 403 | 3 | PASS |
| API-25 | POST /cars/staff/rentals/1/status/ обычным пользователем -> 403 | POST /cars/staff/rentals/1/status/ | 403 | 4 | PASS |
| API-26 | GET /cars/my/?client=1&user=2 — подмена идентификатора не раскрывает чужие данные | GET /cars/my/?client=1&user=2&id=2 | 200 | 9 | PASS |
| API-27 | POST /users/logout/ — выход | POST /users/logout/ | 302 | 5 | PASS |
| API-28 | GET /cars/my/ после выхода -> 302 на вход | GET /cars/my/ | 302 | 1 | PASS |

### 06 Сотрудник: управление прокатами и JSON-API

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|----------------------------------------------------------|----------------------------------|---------|---------|---------|
| API-29 | POST /users/login/ сотрудник | POST /users/login/ | 302 | 163 | PASS |
| API-30 | GET /cars/staff/rentals/ — все прокаты | GET /cars/staff/rentals/ | 200 | 19 | PASS |
| API-31 | POST /cars/staff/rentals/{{rental_id}}/status/ -> returned | POST /cars/staff/rentals/1/status/ | 200 | 16 | PASS |
| API-32 | POST /contacts/api/employees/add/ корректные данные -> 201 | POST /contacts/api/employees/add/ | 201 | 6 | PASS |
| API-33 | POST /contacts/api/employees/add/ некорректное ФИО -> 400 | POST /contacts/api/employees/add/ | 400 | 4 | PASS |
| API-34 | GET /contacts/api/employees/ — новый сотрудник в списке | GET /contacts/api/employees/ | 200 | 4 | PASS |
| API-35 | POST /users/logout/ — выход сотрудника | POST /users/logout/ | 302 | 6 | PASS |

### 07 Известные дефекты (ожидаемо красные до исправления)

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------------------|--------------------------------------------|---------|---------|-------------|
| API-36 | [DEF-01] POST /users/login/?next=http://evil.example/ не должен вести на внешний сайт | POST /users/login/?next=http://evil.example/ | 302 | 166 | FAIL (дефект) |
| API-37 | POST /users/logout/ — подготовка к следующей проверке (анонимный посетитель) | POST /users/logout/ | 302 | 7 | PASS |
| API-38 | [DEF-07] GET /cars/statistics/ анонимом -> должен вести на /users/login/ | GET /cars/statistics/ | 302 | 3 | FAIL (дефект) |
| API-39 | [DEF-08] 404 должна содержать навигацию сайта | GET /no/such/endpoint/ | 404 | 2 | FAIL (дефект) |

### 08 Новый клиент: регистрация и прокат со страницы автомобиля

| ID | Запрос | Метод и путь | Код | мс | Результат |
|---------|------------------------------------------------------------|---------------------|---------|---------|---------|
| API-40 | POST /users/register/ неверные email и телефон -> 200 с ошибками | POST /users/register/ | 200 | 9 | PASS |
| API-41 | POST /users/register/ корректные данные -> 302, вход выполнен | POST /users/register/ | 302 | 183 | PASS |
| API-42 | GET /users/profile/ — личный кабинет нового клиента | GET /users/profile/ | 200 | 8 | PASS |
| API-43 | GET /cars/{{car_id}}/rent/ — форма оформления проката | GET /cars/1/rent/ | 200 | 10 | PASS |
| API-44 | POST /cars/{{car_id}}/rent/ дата выдачи в прошлом -> 200 с ошибкой | POST /cars/1/rent/ | 200 | 8 | PASS |
| API-45 | POST /cars/{{car_id}}/rent/ корректные данные -> 302 на «Мои прокаты» | POST /cars/1/rent/ | 302 | 8 | PASS |
| API-46 | GET /cars/my/ — прокат нового клиента со статусом «Активен» | GET /cars/my/ | 200 | 7 | PASS |
| API-47 | POST /users/logout/ — выход нового клиента | POST /users/logout/ | 302 | 4 | PASS |

Коллекция также прогнана в **Postman Runner** (окружение «RentCar local», 1 итерация): 95 проверок, 92 успешных, 3 неуспешные — API-36, API-38, API-39 (известные дефекты DEF-01, DEF-07, DEF-08). Результат совпал с прогоном `replay.py`.

![Отчёт Postman Runner](evidence/postman_runner.png)
