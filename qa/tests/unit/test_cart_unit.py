"""Модульные тесты корзины на основе сессии: сессия — обычный dict, БД не нужна; PromoCode — mock."""
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import pytest

from cart.cart import CART_SESSION_KEY, MAX_DAYS, MIN_DAYS, PROMO_SESSION_KEY, Cart

pytestmark = pytest.mark.unit


class FakeSession(dict):
    modified = False


def make_cart(data=None, promo_code=None):
    session = FakeSession()
    if data is not None:
        session[CART_SESSION_KEY] = data
    if promo_code:
        session[PROMO_SESSION_KEY] = promo_code
    return Cart(SimpleNamespace(session=session)), session


def test_add_new_car_starts_with_one_day():
    # Arrange
    cart, session = make_cart()
    # Act
    cart.add(5)
    # Assert
    assert session[CART_SESSION_KEY] == {'5': 1}


def test_add_same_car_twice_adds_a_day():
    # Arrange
    cart, session = make_cart()
    cart.add(5)
    # Act
    cart.add(5)
    # Assert
    assert session[CART_SESSION_KEY]['5'] == 2


def test_increase_is_capped_at_max_days():
    # Arrange
    cart, session = make_cart({'1': MAX_DAYS})
    # Act
    cart.increase(1)
    # Assert
    assert session[CART_SESSION_KEY]['1'] == MAX_DAYS


def test_decrease_never_goes_below_min_days():
    # Arrange
    cart, session = make_cart({'1': MIN_DAYS})
    # Act
    cart.decrease(1)
    # Assert
    assert session[CART_SESSION_KEY]['1'] == MIN_DAYS


def test_remove_deletes_only_selected_car():
    # Arrange
    cart, session = make_cart({'1': 2, '2': 3})
    # Act
    cart.remove(1)
    # Assert
    assert session[CART_SESSION_KEY] == {'2': 3}


@pytest.mark.parametrize('raw,expected', [
    ({'1': '3'}, {'1': 3}),                      # строки приводятся к числам
    ({'1': 0}, {'1': MIN_DAYS}),                 # меньше минимума -> минимум
    ({'1': 999}, {'1': MAX_DAYS}),               # больше максимума -> максимум
    ('не словарь', {}),                          # испорченная сессия
])
def test_corrupted_session_is_sanitized(raw, expected):
    # Act
    cart, _ = make_cart(raw)
    # Assert
    assert cart.data == expected


def test_apply_promo_empty_code_is_rejected_without_db_access():
    # Arrange
    cart, _ = make_cart()
    # Act
    with mock.patch('cart.cart.PromoCode') as promo_cls:
        ok, text = cart.apply_promo('   ')
    # Assert
    assert ok is False and 'Введите промокод' in text
    # Act
    promo_cls.objects.filter.assert_not_called()


def test_apply_promo_unknown_code_is_rejected():
    # Arrange
    cart, _ = make_cart()
    # Act
    with mock.patch('cart.cart.PromoCode') as promo_cls:
        promo_cls.objects.filter.return_value.first.return_value = None
        ok, text = cart.apply_promo('NOPE')
    # Assert
    assert ok is False and 'не существует' in text


def test_apply_promo_expired_code_is_rejected():
    # Arrange
    cart, session = make_cart()
    expired = SimpleNamespace(code='OLD', is_currently_valid=False, discount_pct=Decimal('10'))
    # Act
    with mock.patch('cart.cart.PromoCode') as promo_cls:
        promo_cls.objects.filter.return_value.first.return_value = expired
        ok, _ = cart.apply_promo('old')
    # Assert
    assert ok is False and PROMO_SESSION_KEY not in session


def test_apply_promo_valid_code_is_saved_in_session():
    # Arrange
    cart, session = make_cart()
    good = SimpleNamespace(code='SUMMER', is_currently_valid=True, discount_pct=Decimal('15'))
    # Act
    with mock.patch('cart.cart.PromoCode') as promo_cls:
        promo_cls.objects.filter.return_value.first.return_value = good
        ok, text = cart.apply_promo(' summer ')
    # Assert
    assert ok is True and session[PROMO_SESSION_KEY] == 'SUMMER' and '15' in text


@pytest.mark.parametrize('pct,expected_discount,expected_total', [
    ('0', '0.00', '300.00'), ('10', '30.00', '270.00'), ('100', '300.00', '0.00'),
])
def test_totals_apply_discount_percentage(pct, expected_discount, expected_total):
    # Arrange
    cart, _ = make_cart()
    items = [{'car': object(), 'days': 3, 'subtotal': Decimal('300.00')}]
    promo = SimpleNamespace(discount_pct=Decimal(pct))
    # Act
    with mock.patch.object(Cart, 'promo', new_callable=mock.PropertyMock, return_value=promo):
        totals = cart.get_totals(items)
    # Assert
    assert totals['discount'] == Decimal(expected_discount)
    assert totals['total'] == Decimal(expected_total)
    assert totals['days_total'] == 3
