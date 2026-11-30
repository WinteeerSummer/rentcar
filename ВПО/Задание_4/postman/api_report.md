# Отчёт прогона API-коллекции

Сервер: `http://127.0.0.1:8000`. Запросов: 47, проверок: 95, успешных: 92, неуспешных: 3.
Без раздела «Известные дефекты»: запросов 44, все проверки успешны: да.

| ID | Запрос | Код | мс | Результат |
|---|---|---|---|---|
| API-01 | GET /users/login/ — страница входа и CSRF-cookie | 200 | 7 | PASS |
| API-02 | GET /cars/ — каталог открыт без авторизации | 200 | 10 | PASS |
| API-03 | GET /cars/?q=audi — поиск | 200 | 13 | PASS |
| API-04 | GET /cars/{{car_id}}/ — карточка автомобиля | 200 | 265 | PASS |
| API-05 | GET /contacts/api/employees/ — JSON-список сотрудников | 200 | 3 | PASS |
| API-06 | GET /cars/?page=999 — несуществующая страница -> 404 | 404 | 4 | PASS |
| API-07 | GET /cars/999999/ — несуществующий автомобиль -> 404 | 404 | 6 | PASS |
| API-08 | GET /несуществующий/ — ручки нет -> 404 | 404 | 2 | PASS |
| API-09 | GET /cars/my/ без входа -> 302 на /users/login/ | 302 | 2 | PASS |
| API-10 | GET /cart/payment/ без входа -> 302 на вход | 302 | 1 | PASS |
| API-11 | POST /contacts/api/employees/add/ без входа -> 403 JSON | 403 | 1 | PASS |
| API-12 | POST /cart/clear/ без CSRF-токена -> 403 | 403 | 3 | PASS |
| API-13 | GET /cart/add/{{car_id}}/ — метод не разрешён -> 405 | 405 | 1 | PASS |
| API-14 | POST /users/login/ неверный пароль -> 200 с сообщением | 200 | 162 | PASS |
| API-15 | POST /users/login/ верные данные -> 302 на главную | 302 | 176 | PASS |
| API-16 | POST /cart/add/{{car_id}}/ — добавить в корзину | 302 | 8 | PASS |
| API-17 | GET /cart/ — автомобиль в корзине | 200 | 12 | PASS |
| API-18 | POST /cart/promo/ просроченный код | 200 | 16 | PASS |
| API-19 | POST /cart/promo/ действующий код QA10 | 200 | 17 | PASS |
| API-20 | POST /cart/payment/ неверный номер карты -> 200 с ошибкой | 200 | 14 | PASS |
| API-21 | POST /cart/payment/ верные данные -> 302 на «Мои прокаты» | 302 | 12 | PASS |
| API-22 | GET /cars/my/ — оформленный прокат со статусом «Активен» | 200 | 9 | PASS |
| API-23 | GET /cars/staff/rentals/ обычным пользователем -> 403 | 403 | 4 | PASS |
| API-24 | GET /cars/staff/clients/1/ (чужая карточка, подмена id) -> 403 | 403 | 3 | PASS |
| API-25 | POST /cars/staff/rentals/1/status/ обычным пользователем -> 403 | 403 | 4 | PASS |
| API-26 | GET /cars/my/?client=1&user=2 — подмена идентификатора не раскрывает чужие данные | 200 | 9 | PASS |
| API-27 | POST /users/logout/ — выход | 302 | 5 | PASS |
| API-28 | GET /cars/my/ после выхода -> 302 на вход | 302 | 1 | PASS |
| API-29 | POST /users/login/ сотрудник | 302 | 163 | PASS |
| API-30 | GET /cars/staff/rentals/ — все прокаты | 200 | 19 | PASS |
| API-31 | POST /cars/staff/rentals/{{rental_id}}/status/ -> returned | 200 | 16 | PASS |
| API-32 | POST /contacts/api/employees/add/ корректные данные -> 201 | 201 | 6 | PASS |
| API-33 | POST /contacts/api/employees/add/ некорректное ФИО -> 400 | 400 | 4 | PASS |
| API-34 | GET /contacts/api/employees/ — новый сотрудник в списке | 200 | 4 | PASS |
| API-35 | POST /users/logout/ — выход сотрудника | 302 | 6 | PASS |
| API-36 | [DEF-01] POST /users/login/?next=http://evil.example/ не должен вести на внешний сайт | 302 | 166 | FAIL (известный дефект) |
|  | ↳ не выполнено: Заголовок Location !~ /evil\.example/ | | | |
| API-37 | POST /users/logout/ — подготовка к следующей проверке (анонимный посетитель) | 302 | 7 | PASS |
| API-38 | [DEF-07] GET /cars/statistics/ анонимом -> должен вести на /users/login/ | 302 | 3 | FAIL (известный дефект) |
|  | ↳ не выполнено: Заголовок Location ~ /^/users/login// | | | |
| API-39 | [DEF-08] 404 должна содержать навигацию сайта | 404 | 2 | FAIL (известный дефект) |
|  | ↳ не выполнено: Тело содержит «Каталог» | | | |
| API-40 | POST /users/register/ неверные email и телефон -> 200 с ошибками | 200 | 9 | PASS |
| API-41 | POST /users/register/ корректные данные -> 302, вход выполнен | 302 | 183 | PASS |
| API-42 | GET /users/profile/ — личный кабинет нового клиента | 200 | 8 | PASS |
| API-43 | GET /cars/{{car_id}}/rent/ — форма оформления проката | 200 | 10 | PASS |
| API-44 | POST /cars/{{car_id}}/rent/ дата выдачи в прошлом -> 200 с ошибкой | 200 | 8 | PASS |
| API-45 | POST /cars/{{car_id}}/rent/ корректные данные -> 302 на «Мои прокаты» | 302 | 8 | PASS |
| API-46 | GET /cars/my/ — прокат нового клиента со статусом «Активен» | 200 | 7 | PASS |
| API-47 | POST /users/logout/ — выход нового клиента | 302 | 4 | PASS |
