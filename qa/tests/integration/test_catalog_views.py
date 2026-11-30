"""Интеграционные тесты каталога: поиск, фильтр, сортировка, пагинация (Django test client + БД)."""
import pytest
from django.urls import reverse

from qa.conftest import make_car

pytestmark = [pytest.mark.integration, pytest.mark.django_db]
URL = reverse('car_rental:car_list')


@pytest.fixture
def fleet():
    return [
        make_car('50', brand='Audi', model_name='A4', body='Седан', year=2018),
        make_car('80', brand='BMW', model_name='X5', body='Кроссовер', year=2022),
        make_car('30', brand='Ford', model_name='Focus', body='Хэтчбек', year=2015),
        make_car('120', brand='Volvo', model_name='S90', body='Седан', year=2020),
    ]


def names(response):
    return [str(c.car_model) for c in response.context['cars']]


def test_catalog_open_without_authorization(client, fleet):
    # Act & Assert
    assert client.get(URL).status_code == 200


def test_default_page_size_is_three(client, fleet):
    # Act
    response = client.get(URL)
    # Assert
    assert len(names(response)) == 3 and response.context['is_paginated']


@pytest.mark.parametrize('per_page,expected', [('3', 3), ('12', 4), ('5', 3), ('abc', 3)])
def test_per_page_whitelist(client, fleet, per_page, expected):
    # Act & Assert
    assert len(names(client.get(URL, {'per_page': per_page}))) == expected


def test_page_out_of_range_gives_404(client, fleet):
    # Act & Assert
    assert client.get(URL, {'page': 99}).status_code == 404


@pytest.mark.parametrize('query,expected', [
    ('audi', ['Audi A4']), ('Седан', ['Audi A4', 'Volvo S90']), ('zzz', []),
])
def test_search_by_brand_model_and_body_type(client, fleet, query, expected):
    # Act & Assert
    assert sorted(names(client.get(URL, {'q': query, 'per_page': 12}))) == expected


@pytest.mark.parametrize('sort,first', [
    ('price', 'Ford Focus'), ('-price', 'Volvo S90'), ('-year', 'BMW X5'), ('unknown', 'Audi A4'),
])
def test_sorting(client, fleet, sort, first):
    # Act & Assert
    assert names(client.get(URL, {'sort': sort, 'per_page': 12}))[0] == first


def test_filter_by_body_type(client, fleet):
    # Act
    body = fleet[0].car_model.body_type
    # Assert
    assert sorted(names(client.get(URL, {'body_type': body.pk, 'per_page': 12}))) == ['Audi A4', 'Volvo S90']


@pytest.mark.defect
@pytest.mark.xfail(strict=True, reason='DEF-05: на SQLite icontains не учитывает регистр кириллицы — «седан» не находит «Седан»')
def test_search_cyrillic_is_case_insensitive(client, fleet):
    # Act & Assert
    assert sorted(names(client.get(URL, {'q': 'седан', 'per_page': 12}))) == ['Audi A4', 'Volvo S90']


@pytest.mark.parametrize('payload', ["' OR 1=1 --", '<script>alert(1)</script>'])
def test_search_with_special_characters_does_not_break(client, fleet, payload):
    # Act
    response = client.get(URL, {'q': payload})
    # Assert
    assert response.status_code == 200
    assert '<script>alert(1)</script>' not in response.content.decode()      # вывод экранируется


def test_car_detail_ok_and_404(client, fleet, monkeypatch):
    # Act
    monkeypatch.setattr('car_rental.views.fetch_exchange_rates', lambda: None)
    # Assert
    assert client.get(reverse('car_rental:car_detail', args=[fleet[0].pk])).status_code == 200
    assert client.get(reverse('car_rental:car_detail', args=[999999])).status_code == 404
