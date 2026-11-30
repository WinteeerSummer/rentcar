"""Интеграционные тесты оформления проката, «Мои прокаты» и staff-интерфейса."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from car_rental.models import Client, Rental
from qa.conftest import make_car, make_client, make_rental, make_user

pytestmark = [pytest.mark.integration, pytest.mark.django_db]
today = lambda: timezone.now().date()  # noqa: E731


def test_rent_requires_login(client, car):
    # Act
    response = client.get(reverse('car_rental:rent_car', args=[car.pk]))
    # Assert
    assert response.status_code == 302 and response['Location'].startswith('/users/login/')


def test_rent_creates_client_profile_and_rental(logged, user, car):
    # Act
    response = logged.post(reverse('car_rental:rent_car', args=[car.pk]),
                           {'car': car.pk, 'issue_date': today().isoformat(), 'days_count': 3})
    # Assert
    assert response.status_code == 302
    # Act
    rental = Rental.objects.get()
    # Assert
    assert rental.client.user == user and rental.total_sum == car.daily_price * 3
    assert Client.objects.filter(user=user).count() == 1


@pytest.mark.parametrize('days,date_delta', [(0, 0), (-2, 0), (2, -1)])
def test_rent_invalid_data_does_not_create_rental(logged, car, days, date_delta):
    # Act
    response = logged.post(reverse('car_rental:rent_car', args=[car.pk]),
                           {'car': car.pk, 'issue_date': (today() + timedelta(days=date_delta)).isoformat(),
                            'days_count': days})
    # Assert
    assert response.status_code == 200 and Rental.objects.count() == 0


def test_my_rentals_shows_only_own(client):
    # Arrange
    mine = make_rental(client=make_client(make_user('mine')))
    foreign = make_rental(client=make_client(make_user('foreign')))
    client.login(username='mine', password='Qa-Pass-12345')
    # Act
    shown = list(client.get(reverse('car_rental:my_rentals')).context['rentals'])
    # Assert
    assert shown == [mine] and foreign not in shown


def test_my_rentals_without_client_profile_is_empty(logged):
    # Act & Assert
    assert list(logged.get(reverse('car_rental:my_rentals')).context['rentals']) == []


def test_staff_rentals_filter_by_status_and_search(staff_logged):
    # Arrange
    make_rental(status=Rental.STATUS_ACTIVE, client=make_client(make_user(), last_name='Sidorov'))
    make_rental(status=Rental.STATUS_RETURNED, client=make_client(make_user(), last_name='Орлов'))
    # Act
    url = reverse('car_rental:staff_rentals')
    # Assert
    assert len(staff_logged.get(url, {'status': 'returned'}).context['rentals']) == 1
    assert len(staff_logged.get(url, {'q': 'sidor'}).context['rentals']) == 1
    assert len(staff_logged.get(url).context['rentals']) == 2


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-05: поиск по фамилии на кириллице чувствителен к регистру (SQLite)')
def test_staff_search_cyrillic_lowercase(staff_logged):
    # Act
    make_rental(client=make_client(make_user(), last_name='Сидоров'))
    # Assert
    assert len(staff_logged.get(reverse('car_rental:staff_rentals'), {'q': 'сидоров'}).context['rentals']) == 1


@pytest.mark.parametrize('name', ['staff_rentals', 'staff_clients', 'statistics'])
def test_staff_pages_forbidden_for_regular_user(logged, name):
    # Act
    response = logged.get(reverse(f'car_rental:{name}'))
    # Assert
    assert response.status_code in (302, 403)
    assert response.status_code != 200


def test_statistics_page_with_data(staff_logged, monkeypatch):
    # Arrange
    monkeypatch.setattr('car_rental.views.fetch_random_user', lambda: None)
    monkeypatch.setattr('car_rental.views.fetch_exchange_rates', lambda: None)
    make_rental(days=2)
    make_rental(days=5)
    # Act
    stats = staff_logged.get(reverse('car_rental:statistics')).context['stats']
    # Assert
    assert stats['total_count'] == 2 and stats['max_total'] >= stats['min_total']


def test_staff_client_detail_totals(staff_logged):
    # Arrange
    client = make_client()
    make_rental(client=client, car=make_car('100'), days=2)
    make_rental(client=client, car=make_car('50'), days=1)
    # Act
    context = staff_logged.get(reverse('car_rental:staff_client_detail', args=[client.pk])).context
    # Assert
    assert context['total_spent'] == 250


@pytest.mark.parametrize('new_status,changed', [('returned', True), ('cancelled', True), ('nonsense', False), ('', False)])
def test_staff_changes_rental_status(staff_logged, new_status, changed):
    # Arrange
    rental = make_rental()
    staff_logged.post(reverse('car_rental:staff_rental_status', args=[rental.pk]), {'status': new_status})
    # Act
    rental.refresh_from_db()
    # Assert
    assert (rental.status == new_status) is changed


def test_status_change_does_not_recalculate_money(staff_logged):
    # Arrange
    rental = make_rental(days=3, car=make_car('100'))
    before = rental.total_sum
    staff_logged.post(reverse('car_rental:staff_rental_status', args=[rental.pk]), {'status': 'returned'})
    # Act
    rental.refresh_from_db()
    # Assert
    assert rental.total_sum == before
