"""Общие фикстуры QA-набора. Каждый тест получает свои данные (независимость тестов)."""
import itertools
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from car_rental.models import BodyType, Car, CarModel, CarPark, Client, Discount, Fine, Rental
from promos.models import PromoCode

_counter = itertools.count(1)


def make_car(price='100.00', brand='Skoda', model_name=None, body='Седан', plate=None, year=2020):
    n = next(_counter)
    body_type, _ = BodyType.objects.get_or_create(name=body)
    car_model, _ = CarModel.objects.get_or_create(
        brand=brand, model_name=model_name or f'Model{n}', defaults={'body_type': body_type}
    )
    park, _ = CarPark.objects.get_or_create(name='Центральный', defaults={'address': 'Минск, ул. Ленина, 1'})
    return Car.objects.create(
        license_plate=plate or f'{1000 + n} AB-7', car_model=car_model, car_park=park,
        year=year, car_value=Decimal('20000'), daily_price=Decimal(price),
    )


def make_user(username=None, staff=False, password='Qa-Pass-12345', **extra):
    n = next(_counter)
    username = username or f'user{n}'
    return User.objects.create_user(
        username=username, password=password, is_staff=staff,
        first_name=extra.pop('first_name', 'Иван'), last_name=extra.pop('last_name', 'Петров'),
        email=extra.pop('email', f'{username}@example.com'), **extra,
    )


def make_client(user=None, **kw):
    user = user or make_user()
    defaults = dict(last_name='Петров', first_name='Иван', address='Минск',
                    phone='+375 (29) 111-22-33', birth_date=date(1990, 5, 17))
    defaults.update(kw)
    return Client.objects.create(user=user, **defaults)


def make_rental(car=None, client=None, days=3, discount=None, issue=None, status=Rental.STATUS_ACTIVE):
    return Rental.objects.create(
        car=car or make_car(), client=client or make_client(), discount=discount,
        issue_date=issue or (timezone.now().date() + timedelta(days=1)), days_count=days, status=status,
    )


def make_promo(code='QA10', pct='10', active=True, start_delta=-1, end_delta=30):
    today = timezone.now().date()
    return PromoCode.objects.create(
        code=code, discount_pct=Decimal(pct), is_active=active,
        valid_from=today + timedelta(days=start_delta), valid_to=today + timedelta(days=end_delta),
    )


@pytest.fixture
def car(db):
    return make_car()


@pytest.fixture
def user(db):
    return make_user('qa_user')


@pytest.fixture
def other_user(db):
    return make_user('qa_other')


@pytest.fixture
def staff_user(db):
    return make_user('qa_staff', staff=True)


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def staff_logged(client, staff_user):
    client.force_login(staff_user)
    return client


@pytest.fixture
def promo(db):
    return make_promo()


@pytest.fixture
def discount(db):
    return Discount.objects.create(name='Тест 10%', percentage=Decimal('10'))


@pytest.fixture
def fine(db):
    return Fine.objects.create(name='Парковка', amount=Decimal('50'))


@pytest.fixture(autouse=True)
def _clear_cache():
    """Тесты независимы: курсы валют кэшируются (DEF-12), поэтому кэш чистится до и после каждого теста."""
    from django.core.cache import cache
    cache.clear()
    yield
    cache.clear()
