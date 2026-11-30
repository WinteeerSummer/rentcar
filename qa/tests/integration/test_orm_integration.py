"""Интеграционные тесты работы моделей с БД: ограничения, каскады, сигналы."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from car_rental.models import Car, Client
from qa.conftest import make_car, make_client, make_rental

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def test_rental_save_computes_sums_and_return_date(discount):
    # Arrange
    car = make_car('100')
    rental = make_rental(car=car, days=4, discount=discount, issue=date(2026, 3, 1))
    # Act
    rental.refresh_from_db()
    # Assert
    assert (rental.rental_sum, rental.discount_sum, rental.total_sum) == (Decimal('400'), Decimal('40'), Decimal('360'))
    assert rental.expected_return_date == date(2026, 3, 5)


def test_fines_added_and_removed_recalculate_total(fine):
    # Arrange
    rental = make_rental(car=make_car('100'), days=2)
    rental.fines.add(fine)
    # Act
    rental.refresh_from_db()
    # Assert
    assert rental.fine_sum == Decimal('50') and rental.total_sum == Decimal('250')
    # Act
    rental.fines.remove(fine)
    rental.refresh_from_db()
    # Assert
    assert rental.fine_sum == 0 and rental.total_sum == Decimal('200')


def test_license_plate_must_be_unique():
    # Arrange
    first = make_car(plate='1234 AB-7')
    # Act & Assert
    with pytest.raises(IntegrityError), transaction.atomic():
        Car.objects.create(license_plate='1234 AB-7', car_model=first.car_model, car_park=first.car_park,
                           year=2020, car_value=1, daily_price=1)


def test_cannot_delete_car_that_has_rentals():
    # Arrange
    rental = make_rental()
    # Act & Assert
    with pytest.raises(ProtectedError):
        rental.car.delete()


def test_deleting_user_cascades_to_client_profile():
    # Arrange
    client = make_client()
    # Act
    client.user.delete()
    # Assert
    assert not Client.objects.filter(pk=client.pk).exists()


def test_rental_days_count_zero_fails_validation():
    # Arrange
    rental = make_rental()
    rental.days_count = 0
    # Act & Assert
    with pytest.raises(ValidationError):
        rental.full_clean()
