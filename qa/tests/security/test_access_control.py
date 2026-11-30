"""Безопасность: доступ без авторизации по прямому URL, права ролей, IDOR, CSRF, XSS, методы."""
import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from qa.conftest import make_car, make_client, make_rental, make_user
from reviews.models import Review

pytestmark = [pytest.mark.security, pytest.mark.django_db]

PROTECTED_FOR_ANONYMOUS = [
    ('car_rental:my_rentals', []), ('cart:payment', []), ('car_rental:rent_car', [1]),
    ('car_rental:staff_rentals', []), ('car_rental:staff_client_detail', [1]),
]
STAFF_ONLY = ['car_rental:staff_rentals', 'car_rental:statistics']


@pytest.mark.parametrize('name,args', PROTECTED_FOR_ANONYMOUS)
def test_anonymous_direct_url_redirects_to_login(client, name, args):
    # Arrange
    make_car()                                        # id=1 существует, чтобы не получить 404 вместо редиректа
    # Act
    response = client.get(reverse(name, args=args))
    # Assert
    assert response.status_code == 302
    assert response['Location'].startswith('/users/login/')


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-07: анонимный посетитель страницы статистики попадает на главную, а не на форму входа')
def test_statistics_anonymous_is_redirected_to_login(client):
    # Act
    response = client.get(reverse('car_rental:statistics'))
    # Assert
    assert response['Location'].startswith('/users/login/')


@pytest.mark.parametrize('name', STAFF_ONLY)
def test_regular_user_cannot_open_staff_pages(logged, name):
    # Act & Assert
    assert logged.get(reverse(name)).status_code in (302, 403)


def test_regular_user_cannot_change_rental_status(logged):
    # Arrange
    rental = make_rental()
    response = logged.post(reverse('car_rental:staff_rental_status', args=[rental.pk]), {'status': 'returned'})
    # Act
    rental.refresh_from_db()
    # Assert
    assert response.status_code == 403 and rental.status == 'active'


def test_idor_my_rentals_ignores_foreign_identifiers(client):
    """Подмена идентификатора (?client=, ?user=, ?id=) не раскрывает чужие прокаты."""
    # Arrange
    owner = make_user('owner')
    foreign = make_rental(client=make_client(make_user('stranger'), last_name='Чужой'))
    client.force_login(owner)
    for param in ('client', 'user', 'id', 'pk'):
        response = client.get(reverse('car_rental:my_rentals'), {param: foreign.client.pk})
        assert foreign not in list(response.context['rentals'])
        assert 'Чужой' not in response.content.decode()


def test_idor_status_change_by_id_substitution_denied_for_other_user(client):
    # Arrange
    attacker = make_user('attacker')
    victim_rental = make_rental()
    client.force_login(attacker)
    for pk in (victim_rental.pk, victim_rental.pk + 1):
        assert client.post(reverse('car_rental:staff_rental_status', args=[pk]), {'status': 'cancelled'}).status_code in (403, 404)
    # Act
    victim_rental.refresh_from_db()
    # Assert
    assert victim_rental.status == 'active'


@pytest.mark.parametrize('name,args', [
    ('cart:add', [1]), ('cart:clear', []), ('cart:promo', []),
])
def test_cart_mutations_reject_get(client, name, args):
    # Act
    make_car()
    # Assert
    assert client.get(reverse(name, args=args)).status_code == 405


def test_csrf_token_is_required_for_post(user):
    # Arrange
    strict = HttpClient(enforce_csrf_checks=True)
    # Act
    strict.force_login(user)
    # Assert
    assert strict.post(reverse('cart:clear')).status_code == 403
    assert strict.post(reverse('reviews:add'), {'rating': 5, 'text': 'x'}).status_code == 403


def test_password_is_stored_hashed(user):
    # Act & Assert
    assert user.password != 'Qa-Pass-12345' and user.password.startswith(('pbkdf2_', 'argon2', 'bcrypt'))


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-01: после входа выполняется редирект на произвольный внешний адрес из параметра next')
@pytest.mark.parametrize('target', ['http://evil.example/', '//evil.example/x'])
def test_login_does_not_redirect_to_external_site(client, user, target):
    # Act
    response = client.post(reverse('users:login') + f'?next={target}', {'username': user.username, 'password': 'Qa-Pass-12345'})
    # Assert
    assert 'evil.example' not in response['Location']


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-01: смена статуса проката перенаправляет на любой http-адрес из поля next')
def test_status_change_does_not_redirect_to_external_site(staff_logged):
    # Arrange
    rental = make_rental()
    # Act
    response = staff_logged.post(reverse('car_rental:staff_rental_status', args=[rental.pk]),
                                 {'status': 'returned', 'next': 'http://evil.example/'})
    # Assert
    assert 'evil.example' not in response['Location']


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-06: поле «Имя» в отзыве защищено только атрибутом readonly (клиентская проверка)')
def test_review_author_name_cannot_be_spoofed(logged, user):
    # Act
    logged.post(reverse('reviews:add'), {'name': 'Директор компании', 'rating': '5', 'text': 'Подмена автора'})
    # Assert
    assert Review.objects.get().name != 'Директор компании'
