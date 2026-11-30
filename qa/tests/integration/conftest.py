import pytest

from car_rental import services

from .stub_server import StubServer

RATES_OK = {'rates': {'USD': 0.3057, 'EUR': 0.2811, 'RUB': 25.01}}
USER_OK = {'results': [{'name': {'first': 'Ann', 'last': 'Lee'}, 'email': 'ann@lee.com',
                        'location': {'country': 'France'}, 'picture': {'thumbnail': 'http://x/t.jpg'}}]}


@pytest.fixture
def stub(monkeypatch):
    """Заглушка внешних API: адреса в модуле services подменяются на локальный сервер."""
    server = StubServer().start()
    server.routes['/rates'] = (200, RATES_OK)
    server.routes['/user'] = (200, USER_OK)
    monkeypatch.setattr(services, 'EXCHANGE_RATES_URL', server.url + '/rates')
    monkeypatch.setattr(services, 'RANDOM_USER_URL', server.url + '/user')
    yield server
    server.stop()
