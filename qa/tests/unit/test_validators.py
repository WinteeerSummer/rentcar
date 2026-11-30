"""Модульные тесты валидаторов: телефон и возраст (car_rental.models, users.models, pages.models)."""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from car_rental.models import validate_age, validate_phone
from users.models import validate_age as users_validate_age
from users.models import validate_phone as users_validate_phone

pytestmark = pytest.mark.unit


@pytest.mark.parametrize('phone', [
    '+375 (29) 123-45-67', '+375 (44) 999-99-99',
])
@pytest.mark.parametrize('validator', [validate_phone, users_validate_phone])
def test_phone_valid_formats_are_accepted(validator, phone):
    # Arrange / Act / Assert: валидный номер не вызывает исключения
    # Arrange
    validator(phone)


@pytest.mark.parametrize('phone', [
    '', '80291112233', '+375 (28) 123-45-67', '+375 (29) 123-4567', '+375 (29) 123-45-6a',
])
@pytest.mark.parametrize('validator', [validate_phone, users_validate_phone])
def test_phone_invalid_formats_raise_validation_error(validator, phone):
    # Act & Assert
    with pytest.raises(ValidationError):
        validator(phone)


@pytest.mark.parametrize('validator', [validate_age, users_validate_age])
def test_age_adult_is_accepted(validator):
    # Arrange
    born = timezone.now().date() - timedelta(days=365 * 30 + 8)
    validator(born)


@pytest.mark.parametrize('years', [0, 10, 17])
@pytest.mark.parametrize('validator', [validate_age, users_validate_age])
def test_age_minor_is_rejected(validator, years):
    # Arrange
    born = timezone.now().date() - timedelta(days=365 * years)
    # Act & Assert
    with pytest.raises(ValidationError) as info:
        validator(born)
    # Assert
    assert 'не менее 18' in str(info.value)


@pytest.mark.parametrize('validator', [validate_age, users_validate_age])
def test_age_future_date_is_rejected(validator):
    # Act & Assert
    with pytest.raises(ValidationError):
        validator(timezone.now().date() + timedelta(days=1))


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-03: возраст считается как days // 365, на границе 18 лет ошибка до 5 дней')
def test_age_boundary_17_years_364_days_must_be_rejected():
    """Человеку нет 18 лет (ему 17 лет и 361 день), но 18*365 дней уже прошло — валидатор пропускает."""
    # Arrange
    today = timezone.now().date()
    born = today.replace(year=today.year - 18) + timedelta(days=4)   # до 18-летия осталось 4 дня
    # Act & Assert
    with pytest.raises(ValidationError):
        validate_age(born)
