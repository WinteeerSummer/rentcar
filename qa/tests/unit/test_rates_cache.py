"""DEF-12: курсы валют кэшируются — внешний сервис не вызывается на каждый просмотр карточки (юнит, requests замокан)."""
from unittest import mock

import pytest
import requests

from car_rental import services

pytestmark = pytest.mark.unit

PAYLOAD = {'rates': {'USD': 0.31, 'EUR': 0.29, 'RUB': 28.5}}


def _ok_response():
    response = mock.Mock()
    response.json.return_value = PAYLOAD
    response.raise_for_status.return_value = None
    return response


def test_second_call_uses_cache_and_does_not_hit_network():
    # Act
    with mock.patch('car_rental.services.requests.get', return_value=_ok_response()) as get:
        first = services.fetch_exchange_rates()
        second = services.fetch_exchange_rates()
    # Assert
    assert first == second == {'USD': 0.31, 'EUR': 0.29, 'RUB': 28.5}
    assert get.call_count == 1


def test_failure_is_cached_briefly_so_dead_service_is_not_hammered():
    # Act & Assert
    with mock.patch('car_rental.services.requests.get', side_effect=requests.ConnectionError('нет сети')) as get:
        assert services.fetch_exchange_rates() is None
        assert services.fetch_exchange_rates() is None
    assert get.call_count == 1


def test_cache_expiry_triggers_new_request():
    # Act
    with mock.patch('car_rental.services.requests.get', return_value=_ok_response()) as get:
        services.fetch_exchange_rates()
        from django.core.cache import cache
        cache.delete(services.RATES_CACHE_KEY)          # имитация истечения срока жизни записи
        services.fetch_exchange_rates()
    # Assert
    assert get.call_count == 2
