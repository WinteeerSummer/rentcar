"""Page Object'ы страниц сайта «Прокат автомобилей»."""
import re

from .base_page import BasePage


class HomePage(BasePage):
    path = '/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.banner = page.locator('[data-slider]').first
        self.cards = page.locator('article.card')

    def open_first_car(self):
        self.cards.first.locator('h3 a').click()


class CatalogPage(BasePage):
    path = '/cars/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.search = page.locator('#f-q')
        self.body_type = page.locator('#f-body')
        self.sort = page.locator('#f-sort')
        self.per_page = page.locator('#f-per-page')
        self.apply = page.get_by_role('button', name='Применить')
        self.rows = page.locator('table.cars-table tbody tr')
        self.reset = page.get_by_role('link', name='Сбросить')

    def find(self, text):
        self.search.fill(text)
        self.apply.click()
        return self

    def sort_by(self, value):
        self.sort.select_option(value)
        self.apply.click()
        return self

    def names(self):
        return [t.strip() for t in self.rows.locator('td:nth-child(2)').all_inner_texts()]

    def prices(self):
        return [float(re.search(r'\d+(?:[.,]\d+)?', t).group().replace(',', '.')) for t in self.rows.locator('td.num').all_inner_texts()]

    def add_to_cart(self, row_index=0):
        self.rows.nth(row_index).get_by_role('button', name=re.compile('корзин', re.IGNORECASE)).click()

    def open_car(self, row_index=0):
        self.rows.nth(row_index).locator('td:nth-child(2) a').click()


class CarDetailPage(BasePage):
    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.add_button = page.get_by_role('button', name=re.compile('корзин', re.IGNORECASE))
        self.rent_link = page.get_by_role('link', name=re.compile('Арендовать|Оформить', re.IGNORECASE))


class CartPage(BasePage):
    path = '/cart/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.rows = page.locator('table.cart-table tbody tr')
        self.increase = page.get_by_role('button', name='Увеличить количество суток')
        self.decrease = page.get_by_role('button', name='Уменьшить количество суток')
        self.remove = page.get_by_role('button', name=re.compile('Удалить'))
        self.clear = page.get_by_role('button', name='Очистить корзину')
        self.promo_input = page.locator('input[name="code"]')
        self.promo_apply = page.get_by_role('button', name='Применить')
        self.pay = page.get_by_role('link', name=re.compile('оплат|Оформить', re.IGNORECASE))
        self.empty_text = page.get_by_text(re.compile('пуста', re.IGNORECASE))

    def apply_promo(self, code):
        self.promo_input.fill(code)
        self.promo_apply.click()


class PaymentPage(BasePage):
    path = '/cart/payment/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.holder = page.locator('#id_card_holder')
        self.number = page.locator('#id_card_number')
        self.expiry = page.locator('#id_expiry')
        self.cvv = page.locator('#id_cvv')
        self.agree = page.locator('#id_agree')
        self.submit = page.locator('#payment-form button[type=submit]')
        self.errors = page.locator('.form-error')

    def fill_card(self, holder='Ivan Ivanov', number='4111 1111 1111 1111', expiry='12/35', cvv='123', agree=True):
        self.holder.fill(holder)
        self.number.fill(number)
        self.expiry.fill(expiry)
        self.cvv.fill(cvv)
        if agree:
            self.agree.check()
        return self

    def pay(self):
        self.submit.click()


class LoginPage(BasePage):
    path = '/users/login/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.username = page.locator('#id_username')
        self.password = page.locator('#id_password')
        self.submit = page.locator('main form').get_by_role('button', name='Войти')

    def login(self, username, password):
        self.username.fill(username)
        self.password.fill(password)
        self.submit.click()


class RegisterPage(BasePage):
    path = '/users/register/'

    FIELDS = ['username', 'first_name', 'last_name', 'email', 'phone', 'birth_date', 'address', 'password1', 'password2']

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.submit = page.locator('main form button[type=submit]')

    def field(self, name):
        return self.page.locator(f'#id_{name}')

    def fill(self, **values):
        for name, value in values.items():
            self.field(name).fill(value)
        return self

    def invalid_fields(self):
        return self.page.evaluate("() => [...document.querySelectorAll('main form :invalid')].map(e => e.name)")


class MyRentalsPage(BasePage):
    path = '/cars/my/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.rows = page.locator('table.rentals-table tbody tr')

    def statuses(self):
        return [t.strip() for t in self.rows.locator('td:nth-last-child(1)').all_inner_texts()]


class StaffRentalsPage(BasePage):
    path = '/cars/staff/rentals/'

    def __init__(self, page, base_url):
        super().__init__(page, base_url)
        self.rows = page.locator('table tbody tr')
