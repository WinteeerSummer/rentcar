"""Модульные тесты форм оплаты и оформления проката (валидация полей без обращения к БД)."""
from datetime import date, timedelta

import pytest
from django.utils import timezone

from car_rental.forms import RentCarForm
from cart.forms import PaymentForm

pytestmark = pytest.mark.unit


def payment_data(**override):
    data = {
        'issue_date': timezone.localdate().isoformat(), 'card_holder': 'Ivan Ivanov',
        'card_number': '1234 5678 9012 3456', 'expiry': f'12/{(date.today().year + 2) % 100:02d}',
        'cvv': '123', 'agree': 'on',
    }
    data.update(override)
    return data


def test_payment_form_valid_data():
    # Act
    form = PaymentForm(payment_data())
    # Assert
    assert form.is_valid(), form.errors
    assert form.cleaned_data['card_number'] == '1234567890123456'
    assert form.cleaned_data['card_holder'] == 'IVAN IVANOV'


@pytest.mark.parametrize('field,value', [
    ('card_number', '1234 5678 9012 345'), ('card_number', 'abcd efgh ijkl mnop'),
    ('card_holder', 'Иван Иванов'), ('expiry', '13/30'), ('expiry', '01/20'),
    ('cvv', '12'), ('issue_date', (timezone.localdate() - timedelta(days=1)).isoformat()), ('agree', ''),
])
def test_payment_form_rejects_invalid_field(field, value):
    # Act
    form = PaymentForm(payment_data(**{field: value}))
    # Assert
    assert not form.is_valid()
    assert field in form.errors


def test_payment_form_today_is_boundary_accepted():
    # Act & Assert
    assert PaymentForm(payment_data(issue_date=timezone.localdate().isoformat())).is_valid()


@pytest.mark.django_db
def test_rent_form_rejects_past_issue_date(car):
    # Act
    form = RentCarForm({'car': car.pk, 'issue_date': (timezone.now().date() - timedelta(days=1)).isoformat(),
                        'days_count': 2}, car=car)
    # Assert
    assert not form.is_valid() and 'issue_date' in form.errors


@pytest.mark.django_db
@pytest.mark.parametrize('days', [0, -1])
def test_rent_form_rejects_non_positive_days(car, days):
    # Act
    form = RentCarForm({'car': car.pk, 'issue_date': timezone.now().date().isoformat(), 'days_count': days}, car=car)
    # Assert
    assert not form.is_valid() and 'days_count' in form.errors


@pytest.mark.django_db
def test_rent_form_accepts_today_and_discount_optional(car):
    # Act
    form = RentCarForm({'car': car.pk, 'issue_date': timezone.now().date().isoformat(), 'days_count': 1}, car=car)
    # Assert
    assert form.is_valid(), form.errors
