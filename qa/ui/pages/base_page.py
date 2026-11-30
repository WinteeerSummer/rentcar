"""Базовый Page Object: шапка сайта, сообщения, переход по адресам."""
from playwright.sync_api import Page, expect


class BasePage:
    path = '/'

    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url.rstrip('/')
        self.logo = page.locator('header a.logo')
        self.nav = page.locator('nav.nav-main')
        self.cart_link = page.locator('a.cart-link')
        self.login_link = page.locator('header').get_by_role('link', name='Войти')
        self.register_link = page.locator('header').get_by_role('link', name='Регистрация')
        self.my_rentals_link = page.locator('header').get_by_role('link', name='Мои прокаты')
        self.logout_button = page.locator('header').get_by_role('button', name='Выйти')
        self.messages = page.locator('.messages .message')
        self.h1 = page.locator('main h1').first

    def open(self, path=None):
        self.page.goto(f'{self.base_url}{path or self.path}')
        return self

    def nav_link(self, text):
        return self.nav.get_by_role('link', name=text, exact=True)

    def go_to(self, text):
        self.nav_link(text).click()

    def expect_heading(self, text):
        expect(self.h1).to_contain_text(text)

    def expect_message(self, text):
        expect(self.messages.filter(has_text=text).first).to_be_visible()

    def cart_count_text(self):
        return self.cart_link.inner_text()

    def logout(self):
        self.logout_button.click()
        expect(self.login_link).to_be_visible()
