# RentCar — прокат автомобилей

Веб-приложение пункта проката автомобилей. **Назначение:** клиент выбирает автомобиль в каталоге, собирает корзину, применяет промокод и
«оплачивает» прокат; сотрудник пункта ведёт прокаты и меняет их статусы. Платёж — имитация: данные карты не передаются и не сохраняются.
**Пользователи:** гость (каталог, корзина, регистрация), клиент (оплата, «Мои прокаты»), сотрудник (`is_staff`: прокаты, клиенты, статистика).

## 1. Технологический стек
| Слой | Технологии |
|---|---|
| Сервер | Python 3.13, Django 6.0, gunicorn |
| Данные | SQLite, ORM Django, миграции |
| Клиент | шаблоны Django, HTML5, CSS (адаптивная вёрстка, тёмная тема), JavaScript |
| Внешние сервисы | ExchangeRate-API, RandomUser API (через `requests`, с таймаутом и кэшем) |
| Тестирование | pytest, pytest-django, pytest-cov, Playwright, Postman, Locust, flake8 |

## 2. Архитектура
![Архитектура](docs/img/architecture.png)

## 3. Модули
| Приложение | Назначение |
|---|---|
| `car_rental` | Каталог, карточка автомобиля, оформление проката, «Мои прокаты», страницы сотрудника, статистика (модели Car, Client, Rental, Discount, Fine) |
| `cart` | Корзина в сессии, промокод, оплата, создание прокатов |
| `users` | Регистрация, вход/выход, профиль |
| `pages` | Главная, контакты, таблица сотрудников и JSON API, справочники |
| `faq`, `news`, `vacancies`, `reviews`, `promos`, `partners` | Контентные разделы |

## 4. Интеграции
| Точка | Где | Что делает | При сбое |
|---|---|---|---|
| База данных | [`rentcar/settings.py`](rentcar/settings.py) (`DATABASES`) | SQLite (`db.sqlite3`) через ORM Django; в [`docker-compose.yml`](docker-compose.yml) — PostgreSQL по `DATABASE_URL` | Ошибка соединения — 500, пишется в журнал |
| Файловая система | [`rentcar/settings.py`](rentcar/settings.py) (`MEDIA_ROOT`, `STATICFILES_DIRS`, `LOGGING`) | `media/` — загруженные фото автомобилей и новостей; `static/` — CSS, JS, изображения; [`logs/django.log`](logs/django.log) — журнал | Нет файла — 404 / сообщение в консоль |
| ExchangeRate-API | [`car_rental/services.py`](car_rental/services.py) | Курсы USD/EUR/RUB для карточки автомобиля, кэш 10 мин | Блок скрывается, сбой пишется в журнал |
| RandomUser API | [`car_rental/services.py`](car_rental/services.py) | Демонстрационные данные пользователя | Возвращается `None`, сбой в журнале |
| JSON API сотрудников | [`pages/api.py`](pages/api.py) | Список и добавление сотрудников | Коды 400/403 |

## 5. Сборка и запуск
```bash
python -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # учётная запись сотрудника
python manage.py runserver         # http://127.0.0.1:8000/
```
Docker: `docker build -t rentcar .` и `docker run -p 8000:8000 rentcar`. Переменные окружения (`.env`): `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`.

## 6. Тестирование
Требования — [`docs/SRS.md`](docs/SRS.md); результаты заданий по тестированию — каталог `ВПО/`; где выполнено каждое требование — **[`ОТЧЕТ_ВПО.md`](%D0%9E%D0%A2%D0%A7%D0%95%D0%A2_%D0%92%D0%9F%D0%9E.md)**.
Запуск тестов и стенда — [`qa/README.md`](qa/README.md). Быстрый старт: `python -m pytest -c qa/pytest.ini qa/tests` (178 тестов, покрытие 75 %).
