"""Интеграционные тесты взаимодействия с внешними сервисами через HTTP-заглушку."""
import time

import pytest
from django.urls import reverse

from car_rental import services
from qa.tests.integration.conftest import RATES_OK

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def test_exchange_rates_are_fetched_over_http(stub):
    # Act & Assert
    assert services.fetch_exchange_rates() == {'USD': 0.3057, 'EUR': 0.2811, 'RUB': 25.01}
    assert stub.requests == ['/rates']


@pytest.mark.parametrize('status', [400, 404, 500, 503])
def test_exchange_rates_http_errors_give_none(stub, status):
    # Act
    stub.routes['/rates'] = (status, {'error': 'x'})
    # Assert
    assert services.fetch_exchange_rates() is None


def test_exchange_rates_timeout_gives_none(stub, monkeypatch):
    # Arrange
    monkeypatch.setattr(services.requests, 'get',
                        lambda url, timeout: services.requests.Session().get(url, timeout=0.2))
    # Act
    stub.routes['/rates'] = (200, lambda: (time.sleep(0.6), RATES_OK)[1])
    # Assert
    assert services.fetch_exchange_rates() is None


def test_car_detail_page_shows_currency_table_when_service_is_up(stub, client, car):
    # Act
    response = client.get(reverse('car_rental:car_detail', args=[car.pk]))
    # Assert
    assert response.status_code == 200
    assert 'в других валютах' in response.content.decode()


def test_car_detail_page_still_works_when_service_is_down(stub, client, car):
    # Arrange
    stub.routes['/rates'] = (500, {'error': 'down'})
    # Act
    response = client.get(reverse('car_rental:car_detail', args=[car.pk]))
    # Assert
    assert response.status_code == 200
    assert 'в других валютах' not in response.content.decode()      # блок скрыт, страница не падает


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-09: блок «Стоимость суток в других валютах» показывает курс, а не пересчитанную стоимость')
def test_car_detail_shows_converted_price_not_just_rate(stub, client, car):
    # car.daily_price = 100 BYN, курс USD = 0.3057  ->  ожидаем 30.57 USD
    # Act
    html = client.get(reverse('car_rental:car_detail', args=[car.pk])).content.decode()
    # Assert
    assert '30.57' in html
