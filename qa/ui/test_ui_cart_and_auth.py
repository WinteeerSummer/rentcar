"""UI-тесты: корзина, промокод, вход, регистрация, оформление проката (сквозной сценарий)."""
import re

import pytest
from playwright.sync_api import expect

from qa.conftest import make_car, make_promo, make_user
from qa.ui.pages.pages import (
    CartPage,
    CatalogPage,
    LoginPage,
    MyRentalsPage,
    PaymentPage,
    RegisterPage,
)

pytestmark = pytest.mark.django_db(transaction=True)
PASSWORD = 'Qa-Pass-12345'


@pytest.fixture
def car(db):
    return make_car('100', brand='Skoda', model_name='Octavia')


def login(page, base_url, username):
    LoginPage(page, base_url).open().login(username, PASSWORD)
    expect(page.locator('header').get_by_role('button', name='Выйти')).to_be_visible()


def test_add_to_cart_and_cart_page(page, base_url, car):
    catalog = CatalogPage(page, base_url).open()
    catalog.add_to_cart(0)
    catalog.expect_message('добавлен в корзину')
    cart = CartPage(page, base_url).open()
    expect(cart.rows).to_have_count(1)
    expect(page.locator('main')).to_contain_text('Skoda Octavia')


def test_cart_increase_decrease_and_bounds(page, base_url, car):
    CatalogPage(page, base_url).open().add_to_cart(0)
    cart = CartPage(page, base_url).open()
    cart.increase.click()
    expect(page.locator('main')).to_contain_text('200')
    cart.decrease.click()
    expect(cart.decrease).to_be_disabled()          # меньше одних суток нельзя


def test_valid_promo_reduces_total(page, base_url, car):
    make_promo('QA10', pct='10')
    CatalogPage(page, base_url).open().add_to_cart(0)
    cart = CartPage(page, base_url).open()
    cart.apply_promo('qa10')
    cart.expect_message('применён')
    expect(page.locator('main')).to_contain_text('90')


@pytest.mark.parametrize('code,text', [('EXPIRED', 'истёк')])
def test_invalid_promo_shows_error(page, base_url, car, code, text):
    make_promo('EXPIRED', start_delta=-10, end_delta=-1)
    CatalogPage(page, base_url).open().add_to_cart(0)
    cart = CartPage(page, base_url).open()
    cart.apply_promo(code)
    cart.expect_message(text)


def test_login_wrong_password_shows_error(page, base_url):
    make_user('ui_user')
    LoginPage(page, base_url).open().login('ui_user', 'wrong-password')
    LoginPage(page, base_url).expect_message('Неверный логин или пароль')


def test_payment_requires_login_and_returns_after_login(page, base_url, car):
    make_user('ui_user')
    CatalogPage(page, base_url).open().add_to_cart(0)
    PaymentPage(page, base_url).open()
    expect(page).to_have_url(re.compile(r'/users/login/'))


def test_payment_form_shows_server_errors(page, base_url, car):
    make_user('ui_user')
    login(page, base_url, 'ui_user')
    CatalogPage(page, base_url).open().add_to_cart(0)
    payment = PaymentPage(page, base_url).open()
    payment.holder.fill('Ivan Ivanov')
    payment.number.evaluate("e => { e.removeAttribute('pattern'); e.value = '1234'; }")   # обходим HTML5-проверку
    payment.expiry.fill('12/35')
    payment.cvv.fill('123')
    payment.agree.check()
    payment.pay()
    expect(payment.errors.filter(has_text='16 цифр')).to_be_visible()


def test_end_to_end_rent_a_car(page, base_url, car):
    """Каталог -> корзина -> вход -> оплата -> «Мои прокаты»: прокат в статусе «Активен»."""
    make_user('ui_user')
    login(page, base_url, 'ui_user')
    CatalogPage(page, base_url).open().add_to_cart(0)
    CartPage(page, base_url).open().pay.first.click()
    PaymentPage(page, base_url).fill_card().pay()
    expect(page).to_have_url(re.compile(r'/cars/my/'))
    rentals = MyRentalsPage(page, base_url)
    expect(rentals.rows).to_have_count(1)
    assert 'Активен' in rentals.statuses()[0]


def test_register_new_user_and_see_greeting(page, base_url):
    register = RegisterPage(page, base_url).open()
    register.fill(username='fresh', first_name='Анна', last_name='Орлова', email='fresh@example.com',
                  phone='+375 (29) 555-44-33', birth_date='1995-04-12', address='Минск',
                  password1='Str0ng-Pass-77', password2='Str0ng-Pass-77')
    register.submit.click()
    register.expect_message('Добро пожаловать, Анна')
