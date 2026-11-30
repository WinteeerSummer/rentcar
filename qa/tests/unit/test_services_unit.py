"""Модульные тесты сервисов: внешние API замоканы (unittest.mock) — сеть не используется."""
from unittest import mock

import pytest
import requests

from car_rental import services

pytestmark = pytest.mark.unit


def fake_response(payload=None, status=200):
    response = mock.Mock()
    response.json.return_value = payload
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(f'{status}')
    return response


RATES = {'rates': {'USD': 0.30571, 'EUR': 0.28111, 'RUB': 25.0123456, 'GBP': 0.2}}
USER = {'results': [{'name': {'first': 'Ann', 'last': 'Lee'}, 'email': 'a@l.com',
                     'location': {'country': 'FR'}, 'picture': {'thumbnail': 'http://x/t.jpg'}}]}


def test_exchange_rates_returns_only_three_currencies_rounded():
    # Act
    with mock.patch('car_rental.services.requests.get', return_value=fake_response(RATES)) as get:
        result = services.fetch_exchange_rates()
    # Assert
    assert result == {'USD': 0.3057, 'EUR': 0.2811, 'RUB': 25.0123}
    assert get.call_args.kwargs['timeout'] == 5          # запрос обязан иметь таймаут


@pytest.mark.parametrize('effect', [
    requests.Timeout('t'), requests.ConnectionError('c'), fake_response(status=500),
])
def test_exchange_rates_returns_none_on_network_errors(effect):
    # Act
    side = {'side_effect': effect} if isinstance(effect, Exception) else {'return_value': effect}
    # Assert
    with mock.patch('car_rental.services.requests.get', **side):
        assert services.fetch_exchange_rates() is None


@pytest.mark.django_db
def test_statistics_without_rentals_has_only_zero_count():
    # Act & Assert
    assert services.get_rental_statistics() == {'total_count': 0}
