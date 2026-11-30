"""Безопасность: сообщения об ошибках без технических деталей; логирование операций и ошибок."""
import logging
from unittest import mock

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from qa.conftest import make_car, make_client, make_rental

pytestmark = [pytest.mark.security, pytest.mark.django_db]
LEAK_MARKERS = ['Traceback', 'File "', 'site-packages', '/home/', 'C:\\', 'SELECT ', 'sqlite3', 'settings.py', 'SECRET_KEY']


@pytest.fixture(autouse=True)
def _capture_non_propagating_loggers(caplog):
    """Логгеры приложений в settings.py имеют propagate=False, и caplog (корневой обработчик) их не видит.
    Подключаем его явно — тогда результат не зависит от версии pytest."""
    attached = [lg for lg in logging.root.manager.loggerDict.values()
                if isinstance(lg, logging.Logger) and not lg.propagate and caplog.handler not in lg.handlers]
    for lg in attached:
        lg.addHandler(caplog.handler)
    yield
    for lg in attached:
        lg.removeHandler(caplog.handler)


def assert_no_leak(text):
    for marker in LEAK_MARKERS:
        assert marker not in text, f'в ответе утечка: {marker}'


@pytest.mark.parametrize('url', ['/no/such/page/', '/cars/999999/', '/cars/abc/', '/news/99999/', '/users/nothing/'])
def test_404_pages_do_not_leak_details(client, url):
    # Act
    response = client.get(url)
    # Assert
    assert response.status_code == 404
    # Act
    assert_no_leak(response.content.decode())


def test_500_page_does_not_leak_stack_trace(user):
    # Arrange
    crash_client = HttpClient(raise_request_exception=False)
    crash_client.force_login(user)
    make_client(user)                      # без профиля клиента представление не обращается к Rental.objects.filter
    with mock.patch('car_rental.views.Rental.objects') as rental_objects:
        rental_objects.filter.side_effect = RuntimeError('секретная внутренняя ошибка /srv/app/db.sqlite3')
        response = crash_client.get(reverse('car_rental:my_rentals'))
    # Act
    body = response.content.decode()
    # Assert
    assert response.status_code in (404, 500)
    assert 'секретная внутренняя ошибка' not in body
    # Act
    assert_no_leak(body)


def test_form_error_messages_are_user_friendly(client):
    # Act
    response = client.post(reverse('users:register'), {'username': 'a'})
    # Assert
    assert response.status_code == 200
    # Act
    assert_no_leak(response.content.decode())


def test_debug_mode_is_off_in_test_settings(settings):
    # Act & Assert
    assert settings.DEBUG is False


def test_failed_login_is_logged_as_warning(client, caplog):
    # Act
    with caplog.at_level(logging.WARNING, logger='users'):
        client.post(reverse('users:login'), {'username': 'ghost', 'password': 'x'})
    # Assert
    assert any('Неудачная попытка входа' in r.message and 'ghost' in r.message for r in caplog.records)


def test_successful_login_and_logout_are_logged(client, user, caplog):
    # Arrange
    with caplog.at_level(logging.INFO, logger='users'):
        client.post(reverse('users:login'), {'username': user.username, 'password': 'Qa-Pass-12345'})
        client.post(reverse('users:logout'))
    # Act
    messages = [r.message for r in caplog.records]
    # Assert
    assert any('Вход' in m for m in messages) and any('Выход' in m for m in messages)


def test_password_is_not_written_to_log(client, user, caplog):
    # Act
    with caplog.at_level(logging.DEBUG):
        client.post(reverse('users:login'), {'username': user.username, 'password': 'Qa-Pass-12345'})
    # Assert
    assert 'Qa-Pass-12345' not in caplog.text


def test_rental_creation_is_logged(client, user, caplog):
    # Arrange
    from django.utils import timezone
    car = make_car()
    client.force_login(user)
    # Act
    with caplog.at_level(logging.INFO, logger='car_rental'):
        client.post(reverse('car_rental:rent_car', args=[car.pk]),
                    {'car': car.pk, 'issue_date': timezone.now().date().isoformat(), 'days_count': 2})
    # Assert
    assert any('Новый прокат' in r.message for r in caplog.records)


def test_status_change_is_logged_with_staff_name(staff_logged, staff_user, caplog):
    # Arrange
    rental = make_rental()
    # Act
    with caplog.at_level(logging.INFO, logger='car_rental'):
        staff_logged.post(reverse('car_rental:staff_rental_status', args=[rental.pk]), {'status': 'returned'})
    # Assert
    assert any('staff_rental_status' in r.message and staff_user.username in r.message for r in caplog.records)


def test_registration_is_logged(client, caplog):
    # Arrange
    data = {'username': 'logged', 'first_name': 'Анна', 'last_name': 'Орлова', 'email': 'l@e.com',
            'phone': '+375 (29) 555-44-33', 'birth_date': '1995-04-12', 'password1': 'Str0ng-Pass-77',
            'password2': 'Str0ng-Pass-77'}
    # Act
    with caplog.at_level(logging.INFO, logger='users'):
        client.post(reverse('users:register'), data)
    # Assert
    assert any('Зарегистрирован новый пользователь' in r.message for r in caplog.records)


def test_log_file_handler_is_configured(settings):
    # Act
    handlers = settings.LOGGING['handlers']
    # Assert
    assert 'file' in handlers and 'console' in handlers


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-08: нет собственной страницы 404 — показывается стандартная заглушка без навигации сайта')
def test_404_page_has_site_navigation(client):
    # Act
    html = client.get('/no/such/page/').content.decode()
    # Assert
    assert 'Каталог' in html and 'href="/"' in html
