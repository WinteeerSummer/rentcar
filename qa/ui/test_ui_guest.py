"""UI-тесты гостя: каталог, поиск, сортировка, пагинация, карточка, навигация (Page Object, явные ожидания)."""
import re

import pytest
from playwright.sync_api import expect

from qa.conftest import make_car
from qa.ui.pages.pages import CarDetailPage, CatalogPage

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fleet(db):
    return [make_car('50', brand='Audi', model_name='A4', body='Седан', year=2018),
            make_car('80', brand='BMW', model_name='X5', body='Кроссовер', year=2022),
            make_car('30', brand='Ford', model_name='Focus', body='Хэтчбек', year=2015),
            make_car('120', brand='Volvo', model_name='S90', body='Седан', year=2020)]


def test_guest_opens_catalog_and_car_card(page, base_url, fleet):
    catalog = CatalogPage(page, base_url).open()
    expect(catalog.rows).to_have_count(3)
    catalog.open_car(0)
    expect(page).to_have_url(re.compile(r'/cars/\d+/$'))
    expect(CarDetailPage(page, base_url).h1).to_contain_text('Audi A4')


def test_search_filters_the_list(page, base_url, fleet):
    catalog = CatalogPage(page, base_url).open().find('ford')
    expect(catalog.rows).to_have_count(1)
    assert 'Ford Focus' in catalog.names()[0]


@pytest.mark.parametrize('value,reverse', [('price', False)])
def test_sort_by_price(page, base_url, fleet, value, reverse):
    catalog = CatalogPage(page, base_url).open()
    catalog.per_page.select_option('6')
    catalog.sort_by(value)
    expect(catalog.rows).to_have_count(4)
    prices = catalog.prices()
    assert prices == sorted(prices, reverse=reverse)


def test_pagination_shows_three_cars_and_second_page_the_rest(page, base_url, fleet):
    catalog = CatalogPage(page, base_url).open()
    expect(catalog.rows).to_have_count(3)
    page.get_by_role('link', name=re.compile('След|2')).first.click()
    expect(catalog.rows).to_have_count(1)


def test_logo_returns_to_home_page(page, base_url):
    catalog = CatalogPage(page, base_url).open()
    catalog.logo.click()
    expect(page).to_have_url(base_url + '/')


def test_catalog_search_field_gets_focus_and_keeps_text(page, base_url, fleet):
    catalog = CatalogPage(page, base_url).open()
    catalog.search.click()
    expect(catalog.search).to_be_focused()
    catalog.search.type('bmw')
    expect(catalog.search).to_have_value('bmw')


def test_button_has_hover_style_change(page, base_url, fleet):
    catalog = CatalogPage(page, base_url).open()
    before = catalog.apply.evaluate('e => getComputedStyle(e).backgroundColor')
    catalog.apply.hover()
    page.wait_for_function(
        "([sel, color]) => getComputedStyle(document.querySelector(sel)).backgroundColor !== color",
        arg=['main form button[type=submit]', before], timeout=3000)


def test_very_long_car_name_does_not_break_layout(page, base_url, db):
    make_car('10', brand='Очень' + 'длинное' * 12, model_name='Модель' * 10)
    CatalogPage(page, base_url).open()
    overflow = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    assert overflow <= 1


def test_empty_catalog_has_no_errors(page, base_url, db):
    catalog = CatalogPage(page, base_url).open()
    expect(catalog.rows).to_have_count(0)
    assert page.console_errors == []


def test_very_short_car_name_is_displayed(page, base_url, db):
    # Arrange
    make_car('10', brand='A', model_name='B')
    # Act
    catalog = CatalogPage(page, base_url).open()
    # Assert
    expect(catalog.rows).to_have_count(1)
    expect(catalog.rows.first).to_contain_text('A B')


def test_catalog_with_many_cars_paginates_without_errors(page, base_url, db):
    # Arrange
    for number in range(60):
        make_car(str(10 + number), brand='Brand%02d' % number, model_name='M')
    # Act
    page.goto(base_url + '/cars/?per_page=12&page=5')
    # Assert
    expect(CatalogPage(page, base_url).rows).to_have_count(12)
    overflow = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    assert overflow <= 1
    assert page.console_errors == []
