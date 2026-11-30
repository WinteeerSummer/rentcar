"""Модульные тесты PromoCode.is_currently_valid (граничные значения дат)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from promos.models import PromoCode

pytestmark = pytest.mark.unit
TODAY = lambda: timezone.now().date()  # noqa: E731


@pytest.mark.parametrize('active,start,end,expected', [
    (True, -5, 5, True),
    (True, 0, 5, True),          # граница: сегодня — первый день
    (True, 1, 5, False),         # ещё не начался
    (True, -5, -1, False),       # уже закончился
    (False, -5, 5, False),       # выключен вручную
])
def test_is_currently_valid(active, start, end, expected):
    # Arrange
    promo = PromoCode(code='X', discount_pct=10, is_active=active,
                      valid_from=TODAY() + timedelta(days=start), valid_to=TODAY() + timedelta(days=end))
    # Act & Assert
    assert promo.is_currently_valid is expected
