"""UI-тесты качества: адаптивность, консоль без ошибок, ответы 404, favicon, доступность."""
import pytest
from playwright.sync_api import expect

from qa.conftest import make_car
from qa.ui.pages.pages import HomePage

pytestmark = pytest.mark.django_db(transaction=True)

PAGES = ['/', '/cars/']


@pytest.mark.parametrize('path', PAGES)
def test_page_has_no_console_errors_and_no_failed_requests(page, base_url, path):
    make_car('10')
    page.goto(base_url + path)
    page.wait_for_load_state('networkidle')
    assert page.console_errors == []
    assert [item for item in page.failed_responses if item[0] >= 400 and 'favicon' not in item[1]] == []


def test_favicon_is_declared_and_reachable(page, base_url):
    HomePage(page, base_url).open()
    hrefs = page.eval_on_selector_all('link[rel~="icon"]', 'els => els.map(e => e.href)')
    assert hrefs, 'в <head> нет <link rel="icon">'
    for href in hrefs:
        assert page.request.get(href).status == 200


# 683×384 — это 1366×768 при масштабе страницы 200 % (CSS-ширина окна уменьшается вдвое)
@pytest.mark.parametrize('width,height', [(360, 640), (683, 384), (1366, 768)], ids=['360px', 'zoom-200%', '1366px'])
@pytest.mark.parametrize('path', ['/', '/cars/', '/cart/', '/users/login/'])
def test_no_horizontal_scroll_on_different_widths(browser, base_url, width, height, path):
    context = browser.new_context(viewport={'width': width, 'height': height})
    context.add_init_script("sessionStorage.setItem('rentcar-age-ok','1')")
    page = context.new_page()
    make_car('10')
    page.goto(base_url + path)
    page.wait_for_load_state('networkidle')
    overflow = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
    context.close()
    assert overflow <= 1, f'горизонтальная прокрутка {overflow}px на ширине {width}'


@pytest.mark.parametrize('viewport', [{'width': 375, 'height': 667}])
def test_mobile_menu_toggle_opens_navigation(page, base_url, viewport):
    home = HomePage(page, base_url).open()
    toggle = page.locator('label[for="nav-toggle"]').first
    if toggle.is_visible():
        toggle.click()
    expect(home.nav_link('Каталог')).to_be_visible()
