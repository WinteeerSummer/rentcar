"""Модульные тесты расчёта сумм проката Rental.calculate_sums / save (без внешних зависимостей)."""
from datetime import date
from decimal import Decimal

import pytest

from car_rental.models import Car, Discount, Rental

pytestmark = pytest.mark.unit


def build(price, days, pct=None, fines=Decimal('0')):
    """Rental без обращения к БД: автомобиль и скидка — несохранённые объекты."""
    rental = Rental(days_count=days, issue_date=date(2026, 1, 1))
    rental.car = Car(daily_price=Decimal(price))                       # не сохраняется в БД
    rental.discount = Discount(percentage=Decimal(pct)) if pct is not None else None
    rental.fine_sum = fines
    return rental


@pytest.mark.parametrize('price,days,pct,fines,rental_sum,discount_sum,total', [
    ('100', 1, None, '0', '100', '0', '100'),                 # граница: минимум 1 сутки
    ('99.99', 7, '10', '0', '699.93', '69.993', '629.937'),
    ('250', 2, '100', '0', '500', '500', '0'),                # скидка 100 %
    ('80', 10, '15', '40', '800', '120', '720'),              # со штрафом
])
def test_calculate_sums_for_different_inputs(price, days, pct, fines, rental_sum, discount_sum, total):
    # Arrange
    rental = build(price, days, pct, Decimal(fines))

    # Act
    rental.calculate_sums()

    # Assert
    assert rental.rental_sum == Decimal(rental_sum)
    assert rental.discount_sum == Decimal(discount_sum)
    assert rental.total_sum == Decimal(total)


def test_total_never_exceeds_rental_sum_plus_fines():
    # Arrange
    rental = build('120', 4, '25', Decimal('10'))
    # Act
    rental.calculate_sums()
    # Assert
    assert rental.total_sum <= rental.rental_sum + rental.fine_sum
