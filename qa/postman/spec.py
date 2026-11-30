"""Декларативное описание API-проверок. Из него строятся:
   1) коллекция Postman (build_collection.py) — скрипты pm.test;
   2) воспроизведение на Python (replay.py) — те же проверки выполняются requests'ом против запущенного сервера.

Проверка (assertion) — кортеж:
  ('status', 200) | ('status_in', [200, 302]) | ('has', 'текст') | ('not_has', 'текст')
  ('header_re', 'Location', r'^/users/login/') | ('header_not_re', 'Location', r'evil')
  ('json_eq', 'ok', True) | ('json_array', 'employees') | ('json_has_key', 'errors.full_name')
  ('cookie_set', 'csrftoken') | ('ctype', 'image/png') | ('time_lt', 3000)
  ('set_var', 'car_id', r'/cars/(\\d+)/')          — извлечь значение из тела ответа (связывание запросов)
  ('set_var_json', 'new_id', 'employee.id')        — извлечь значение из JSON
"""

USER = 'qa_client'
STAFF = 'qa_staff'
PASSWORD = 'QaPass-12345'

# Поля формы: {{today}} подставляется скриптом, {{var}} — переменные коллекции
PAY_OK = {'issue_date': '{{today}}', 'card_holder': 'Ivan Ivanov', 'card_number': '4111 1111 1111 1111',
          'expiry': '12/35', 'cvv': '123', 'agree': 'on'}

# {{$timestamp}} — динамическая переменная Postman: каждый прогон создаёт нового пользователя
REGISTER_OK = {'username': 'newbie{{$timestamp}}', 'first_name': 'Анна', 'last_name': 'Орлова', 'email': 'anna{{$timestamp}}@example.com',
               'phone': '+375 (29) 555-44-33', 'birth_date': '1995-04-12', 'address': 'Минск',
               'password1': 'Str0ng-Pass-77', 'password2': 'Str0ng-Pass-77'}

R = lambda **kw: kw  # noqa: E731

FOLDERS = [
 ('00 Подготовка', [
  R(id='API-01', name='GET /users/login/ — страница входа и CSRF-cookie', method='GET', path='/users/login/',
    tests=[('status', 200), ('has', 'Вход'), ('cookie_set', 'csrftoken'), ('time_lt', 3000)]),
 ]),
 ('01 Каталог (гость, позитивные)', [
  R(id='API-02', name='GET /cars/ — каталог открыт без авторизации', method='GET', path='/cars/',
    tests=[('status', 200), ('has', 'Каталог автомобилей'), ('set_var', 'car_id', r'/cars/(\d+)/'), ('time_lt', 3000)]),
  R(id='API-03', name='GET /cars/?q=audi — поиск', method='GET', path='/cars/?q=audi',
    tests=[('status', 200), ('has', 'Audi'), ('not_has', 'Volvo')]),
  R(id='API-04', name='GET /cars/{{car_id}}/ — карточка автомобиля', method='GET', path='/cars/{{car_id}}/',
    tests=[('status', 200), ('has', 'Добавить в корзину')]),
  R(id='API-05', name='GET /contacts/api/employees/ — JSON-список сотрудников', method='GET', path='/contacts/api/employees/',
    tests=[('status', 200), ('ctype', 'application/json'), ('json_eq', 'ok', True), ('json_array', 'employees')]),
 ]),
 ('02 Негативные (без авторизации)', [
  R(id='API-06', name='GET /cars/?page=999 — несуществующая страница -> 404', method='GET', path='/cars/?page=999', tests=[('status', 404)]),
  R(id='API-07', name='GET /cars/999999/ — несуществующий автомобиль -> 404', method='GET', path='/cars/999999/', tests=[('status', 404)]),
  R(id='API-08', name='GET /несуществующий/ — ручки нет -> 404', method='GET', path='/no/such/endpoint/', tests=[('status', 404), ('not_has', 'Traceback')]),
  R(id='API-09', name='GET /cars/my/ без входа -> 302 на /users/login/', method='GET', path='/cars/my/', follow=False,
    tests=[('status', 302), ('header_re', 'Location', r'^/users/login/')]),
  R(id='API-10', name='GET /cart/payment/ без входа -> 302 на вход', method='GET', path='/cart/payment/', follow=False,
    tests=[('status', 302), ('header_re', 'Location', r'^/users/login/')]),
  R(id='API-11', name='POST /contacts/api/employees/add/ без входа -> 403 JSON', method='POST', path='/contacts/api/employees/add/',
    json={'full_name': 'Иванов Иван', 'description': 'тест', 'phone': '80291112233'},
    tests=[('status', 403), ('json_eq', 'ok', False)]),
  R(id='API-12', name='POST /cart/clear/ без CSRF-токена -> 403', method='POST', path='/cart/clear/', no_csrf=True, tests=[('status', 403)]),
  R(id='API-13', name='GET /cart/add/{{car_id}}/ — метод не разрешён -> 405', method='GET', path='/cart/add/{{car_id}}/', tests=[('status', 405)]),
 ]),
 ('03 Вход клиента', [
  R(id='API-14', name='POST /users/login/ неверный пароль -> 200 с сообщением', method='POST', path='/users/login/',
    form={'username': USER, 'password': 'wrong-password'}, follow=False, tests=[('status', 200), ('has', 'Неверный логин или пароль')]),
  R(id='API-15', name='POST /users/login/ верные данные -> 302 на главную', method='POST', path='/users/login/',
    form={'username': USER, 'password': PASSWORD}, follow=False,
    tests=[('status', 302), ('header_re', 'Location', r'^/$'), ('cookie_set', 'sessionid')]),

 ]),
 ('04 Корзина, промокод, оплата (клиент)', [
  R(id='API-16', name='POST /cart/add/{{car_id}}/ — добавить в корзину', method='POST', path='/cart/add/{{car_id}}/',
    form={'next': '/cart/'}, follow=False, tests=[('status', 302), ('header_re', 'Location', r'^/cart/')]),
  R(id='API-17', name='GET /cart/ — автомобиль в корзине', method='GET', path='/cart/',
    tests=[('status', 200), ('has', 'Корзина заказа'), ('has', 'Выбранные автомобили')]),
  R(id='API-18', name='POST /cart/promo/ просроченный код', method='POST', path='/cart/promo/', form={'code': 'QAOLD'}, follow=True,
    tests=[('status', 200), ('has', 'истёк')]),
  R(id='API-19', name='POST /cart/promo/ действующий код QA10', method='POST', path='/cart/promo/', form={'code': 'QA10'}, follow=True,
    tests=[('status', 200), ('has', 'применён')]),
  R(id='API-20', name='POST /cart/payment/ неверный номер карты -> 200 с ошибкой', method='POST', path='/cart/payment/',
    form={**PAY_OK, 'card_number': '1234'}, follow=False, tests=[('status', 200), ('has', '16 цифр')]),
  R(id='API-21', name='POST /cart/payment/ верные данные -> 302 на «Мои прокаты»', method='POST', path='/cart/payment/',
    form=PAY_OK, follow=False, tests=[('status', 302), ('header_re', 'Location', r'^/cars/my/')]),
  R(id='API-22', name='GET /cars/my/ — оформленный прокат со статусом «Активен»', method='GET', path='/cars/my/',
    tests=[('status', 200), ('has', 'Активен')]),
 ]),
 ('05 Права доступа и IDOR (клиент)', [
  R(id='API-23', name='GET /cars/staff/rentals/ обычным пользователем -> 403', method='GET', path='/cars/staff/rentals/', tests=[('status', 403)]),
  R(id='API-24', name='GET /cars/staff/clients/1/ (чужая карточка, подмена id) -> 403', method='GET', path='/cars/staff/clients/1/', tests=[('status', 403)]),
  R(id='API-25', name='POST /cars/staff/rentals/1/status/ обычным пользователем -> 403', method='POST', path='/cars/staff/rentals/1/status/',
    form={'status': 'returned'}, follow=False, tests=[('status', 403)]),
  R(id='API-26', name='GET /cars/my/?client=1&user=2 — подмена идентификатора не раскрывает чужие данные', method='GET', path='/cars/my/?client=1&user=2&id=2',
    tests=[('status', 200), ('not_has', 'Посторонний')]),
  R(id='API-27', name='POST /users/logout/ — выход', method='POST', path='/users/logout/', follow=False, tests=[('status', 302)]),
  R(id='API-28', name='GET /cars/my/ после выхода -> 302 на вход', method='GET', path='/cars/my/', follow=False,
    tests=[('status', 302), ('header_re', 'Location', r'^/users/login/')]),
 ]),
 ('06 Сотрудник: управление прокатами и JSON-API', [
  R(id='API-29', name='POST /users/login/ сотрудник', method='POST', path='/users/login/', form={'username': STAFF, 'password': PASSWORD},
    follow=False, tests=[('status', 302)]),
  R(id='API-30', name='GET /cars/staff/rentals/ — все прокаты', method='GET', path='/cars/staff/rentals/',
    tests=[('status', 200), ('set_var', 'rental_id', r'/cars/staff/rentals/(\d+)/status/')]),
  R(id='API-31', name='POST /cars/staff/rentals/{{rental_id}}/status/ -> returned', method='POST', path='/cars/staff/rentals/{{rental_id}}/status/',
    form={'status': 'returned', 'next': '/cars/staff/rentals/'}, follow=True, tests=[('status', 200), ('has', 'изменён на')]),
  R(id='API-32', name='POST /contacts/api/employees/add/ корректные данные -> 201', method='POST', path='/contacts/api/employees/add/',
    json={'full_name': 'Иванов Пётр Сергеевич', 'description': 'Выдача автомобилей', 'phone': '80291112233', 'email': 'p@i.by'},
    tests=[('status', 201), ('json_eq', 'ok', True), ('json_eq', 'employee.phone', '+375 (29) 111-22-33'), ('set_var_json', 'new_id', 'employee.id')]),
  R(id='API-33', name='POST /contacts/api/employees/add/ некорректное ФИО -> 400', method='POST', path='/contacts/api/employees/add/',
    json={'full_name': 'Иванов', 'description': 'тест', 'phone': '80291112233'},
    tests=[('status', 400), ('json_eq', 'ok', False), ('json_has_key', 'errors.full_name')]),
  R(id='API-34', name='GET /contacts/api/employees/ — новый сотрудник в списке', method='GET', path='/contacts/api/employees/',
    tests=[('status', 200), ('json_has', 'Иванов')]),
  R(id='API-35', name='POST /users/logout/ — выход сотрудника', method='POST', path='/users/logout/', follow=False, tests=[('status', 302)]),
 ]),
 ('07 Известные дефекты (ожидаемо красные до исправления)', [
  R(id='API-36', name='[DEF-01] POST /users/login/?next=http://evil.example/ не должен вести на внешний сайт', method='POST',
    path='/users/login/?next=http://evil.example/', form={'username': USER, 'password': PASSWORD}, follow=False,
    tests=[('status', 302), ('header_not_re', 'Location', r'evil\.example')]),
  R(id='API-37', name='POST /users/logout/ — подготовка к следующей проверке (анонимный посетитель)', method='POST', path='/users/logout/',
    follow=False, tests=[('status', 302)]),
  R(id='API-38', name='[DEF-07] GET /cars/statistics/ анонимом -> должен вести на /users/login/', method='GET', path='/cars/statistics/', follow=False,
    tests=[('header_re', 'Location', r'^/users/login/')]),
  R(id='API-39', name='[DEF-08] 404 должна содержать навигацию сайта', method='GET', path='/no/such/endpoint/',
    tests=[('status', 404), ('has', 'Каталог')]),
 ]),
 ('08 Новый клиент: регистрация и прокат со страницы автомобиля', [
  R(id='API-40', name='POST /users/register/ неверные email и телефон -> 200 с ошибками', method='POST', path='/users/register/',
    form={'username': 'bad{{$timestamp}}', 'email': 'bad', 'phone': '123'}, follow=False,
    tests=[('status', 200), ('has', 'правильный адрес электронной почты'), ('has', 'Введите номер в формате')]),
  R(id='API-41', name='POST /users/register/ корректные данные -> 302, вход выполнен', method='POST', path='/users/register/',
    form=REGISTER_OK, follow=False, tests=[('status', 302), ('header_re', 'Location', r'^/$'), ('cookie_set', 'sessionid')]),
  R(id='API-42', name='GET /users/profile/ — личный кабинет нового клиента', method='GET', path='/users/profile/',
    tests=[('status', 200), ('has', 'Личный кабинет')]),
  R(id='API-43', name='GET /cars/{{car_id}}/rent/ — форма оформления проката', method='GET', path='/cars/{{car_id}}/rent/',
    tests=[('status', 200), ('has', 'Оформить прокат')]),
  R(id='API-44', name='POST /cars/{{car_id}}/rent/ дата выдачи в прошлом -> 200 с ошибкой', method='POST', path='/cars/{{car_id}}/rent/',
    form={'car': '{{car_id}}', 'issue_date': '2000-01-01', 'days_count': '2'}, follow=False, tests=[('status', 200), ('has', 'прошлом')]),
  R(id='API-45', name='POST /cars/{{car_id}}/rent/ корректные данные -> 302 на «Мои прокаты»', method='POST', path='/cars/{{car_id}}/rent/',
    form={'car': '{{car_id}}', 'issue_date': '{{today}}', 'days_count': '2'}, follow=False,
    tests=[('status', 302), ('header_re', 'Location', r'^/cars/my/')]),
  R(id='API-46', name='GET /cars/my/ — прокат нового клиента со статусом «Активен»', method='GET', path='/cars/my/',
    tests=[('status', 200), ('has', 'Активен')]),
  R(id='API-47', name='POST /users/logout/ — выход нового клиента', method='POST', path='/users/logout/', follow=False, tests=[('status', 302)]),
 ]),
]
