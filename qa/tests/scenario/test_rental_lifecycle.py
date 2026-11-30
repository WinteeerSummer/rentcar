"""Сценарные тесты: жизненный цикл проката Rental (active -> returned | cancelled) через цепочку вызовов.

Диаграмма состояний — docs/04_Диаграмма_состояний.md. Начальное состояние: корзина -> оплата создаёт active.
Конечные: returned, cancelled (из них переходов быть не должно).
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from car_rental.models import Rental
from qa.conftest import make_car, make_promo, make_rental, make_user

pytestmark = [pytest.mark.scenario, pytest.mark.django_db]


def pay_data(**kw):
    data = {'issue_date': timezone.localdate().isoformat(), 'card_holder': 'Ivan Ivanov',
            'card_number': '4111 1111 1111 1111', 'expiry': f'12/{(timezone.now().year + 2) % 100:02d}',
            'cvv': '123', 'agree': 'on'}
    data.update(kw)
    return data


def set_status(client, rental, status):
    return client.post(reverse('car_rental:staff_rental_status', args=[rental.pk]), {'status': status})


def test_full_flow_cart_to_returned(client, user, staff_user):
    # Arrange
    car = make_car('100')
    client.force_login(user)
    # 1. каталог -> добавить в корзину (дважды: +1 сутки) -> увеличить -> оплатить
    client.post(reverse('cart:add', args=[car.pk]))
    client.post(reverse('cart:add', args=[car.pk]))
    # Act
    client.post(reverse('cart:increase', args=[car.pk]))
    # Assert
    assert client.get(reverse('cart:detail')).context['totals']['days_total'] == 3
    # Act
    response = client.post(reverse('cart:payment'), pay_data())
    # Assert
    assert response.status_code == 302 and response['Location'] == reverse('car_rental:my_rentals')
    # 2. создан прокат в состоянии active, корзина очищена
    # Act
    rental = Rental.objects.get()
    # Assert
    assert (rental.status, rental.days_count, rental.total_sum) == ('active', 3, Decimal('300'))
    assert client.get(reverse('cart:detail')).context['items'] == []
    # 3. сотрудник принимает автомобиль -> returned
    # Act
    client.force_login(staff_user)
    set_status(client, rental, 'returned')
    rental.refresh_from_db()
    # Assert
    assert rental.status == 'returned'
    # 4. клиент видит новый статус в «Мои прокаты»
    # Act
    client.force_login(user)
    shown = client.get(reverse('car_rental:my_rentals')).context['rentals']
    # Assert
    assert [r.status for r in shown] == ['returned']


def test_flow_active_to_cancelled(staff_logged):
    # Arrange
    rental = make_rental()
    set_status(staff_logged, rental, 'cancelled')
    # Act
    rental.refresh_from_db()
    # Assert
    assert rental.status == 'cancelled'


def test_promo_flow_discount_is_stored_in_rental(client, user):
    # Arrange
    car = make_car('200')
    make_promo('SALE20', pct='20')
    client.force_login(user)
    client.post(reverse('cart:add', args=[car.pk]))
    # Act
    client.post(reverse('cart:promo'), {'code': 'sale20'})
    # Assert
    assert client.get(reverse('cart:detail')).context['totals']['total'] == Decimal('160.00')
    # Act
    client.post(reverse('cart:payment'), pay_data())
    rental = Rental.objects.get()
    # Assert
    assert rental.discount.percentage == Decimal('20.00') and rental.total_sum == Decimal('160.00')


def test_expired_promo_is_rejected_and_price_stays_full(client, user):
    # Arrange
    car = make_car('100')
    make_promo('OLD', start_delta=-30, end_delta=-1)
    client.force_login(user)
    client.post(reverse('cart:add', args=[car.pk]))
    # Act
    client.post(reverse('cart:promo'), {'code': 'OLD'})
    # Assert
    assert client.get(reverse('cart:detail')).context['totals']['total'] == Decimal('100.00')


def test_payment_with_invalid_card_creates_nothing_and_keeps_cart(client, user):
    # Arrange
    car = make_car('100')
    client.force_login(user)
    client.post(reverse('cart:add', args=[car.pk]))
    # Act
    response = client.post(reverse('cart:payment'), pay_data(card_number='1234'))
    # Assert
    assert response.status_code == 200 and Rental.objects.count() == 0
    assert len(client.get(reverse('cart:detail')).context['items']) == 1


def test_empty_cart_payment_redirects_to_cart(logged):
    # Act & Assert
    assert logged.get(reverse('cart:payment')).status_code == 302


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-02: из конечных состояний returned/cancelled разрешён выход (нет автомата состояний)')
@pytest.mark.parametrize('final', ['returned', 'cancelled'])
def test_final_state_cannot_be_left(staff_logged, final):
    # Arrange
    rental = make_rental(status=final)
    set_status(staff_logged, rental, 'active')
    # Act
    rental.refresh_from_db()
    # Assert
    assert rental.status == final


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-04: нет проверки пересечения периодов аренды одного автомобиля')
def test_same_car_cannot_be_rented_twice_for_overlapping_dates(client):
    # Arrange
    car = make_car('100')
    first, second = make_user('first'), make_user('second')
    day = timezone.now().date() + timedelta(days=5)
    # Act
    for who in (first, second):
        client.force_login(who)
        client.post(reverse('car_rental:rent_car', args=[car.pk]),
                    {'car': car.pk, 'issue_date': day.isoformat(), 'days_count': 3})
    # Assert
    assert Rental.objects.filter(car=car).count() == 1
