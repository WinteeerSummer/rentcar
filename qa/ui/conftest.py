"""Фикстуры UI-тестов (Playwright + pytest-django live_server).

* каждый тест — новый контекст браузера и свои данные в БД (независимость);
* окно «проверка возраста» (ЛР3) закрывается записью в sessionStorage до загрузки страницы;
* при падении теста сохраняется скриншот в qa/results/screenshots/;
* QA_BROWSER=chromium|firefox|webkit, QA_HEADED=1, QA_VIDEO=1 — настройки через переменные окружения.
"""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

# Playwright (sync) держит активный цикл asyncio; Django ORM в тестах вызывается синхронно — это безопасно
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')

RESULTS = Path(__file__).resolve().parent.parent / 'results'
SHOTS = RESULTS / 'screenshots'
VIDEOS = RESULTS / 'videos'
EXTERNAL_NET_ERROR = re.compile(r'ERR_TUNNEL_CONNECTION_FAILED|ERR_NAME_NOT_RESOLVED|ERR_INTERNET_DISCONNECTED|ERR_PROXY')
AGE_OK = "try { sessionStorage.setItem('rentcar-age-ok', '1'); } catch (e) {}"


def pytest_collection_modifyitems(items):
    for item in items:
        if '/qa/ui/' in str(item.fspath).replace('\\', '/'):
            item.add_marker(pytest.mark.ui)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, 'rep_' + outcome.get_result().when, outcome.get_result())


@pytest.fixture(scope='session')
def playwright_instance():
    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope='session')
def browser(playwright_instance):
    kind = os.environ.get('QA_BROWSER', 'chromium')
    launcher = getattr(playwright_instance, kind)
    instance = launcher.launch(headless=os.environ.get('QA_HEADED') != '1')
    yield instance
    instance.close()


@pytest.fixture
def viewport():
    return {'width': 1366, 'height': 768}


@pytest.fixture
def context(browser, viewport, request):
    options = {'viewport': viewport, 'locale': 'ru-RU'}
    if os.environ.get('QA_VIDEO') == '1':
        VIDEOS.mkdir(parents=True, exist_ok=True)
        options['record_video_dir'] = str(VIDEOS)
    ctx = browser.new_context(**options)
    ctx.add_init_script(AGE_OK)
    ctx.set_default_timeout(8000)             # явные ожидания: элемент ждём до 8 с, но не «спим» фиксированно
    yield ctx
    ctx.close()


@pytest.fixture
def page(context, request):
    page = context.new_page()
    page.console_errors = []
    page.failed_responses = []

    def on_console(msg):
        # сетевые сбои внешних ресурсов (Google Fonts в среде без интернета) — не ошибка приложения
        if msg.type == 'error' and not EXTERNAL_NET_ERROR.search(msg.text):
            page.console_errors.append(msg.text)

    page.on('console', on_console)
    page.on('pageerror', lambda e: page.console_errors.append(str(e)))
    page.on('response', lambda r: page.failed_responses.append((r.status, r.url)) if r.status >= 400 else None)
    yield page
    rep = getattr(request.node, 'rep_call', None)
    if rep is not None and rep.failed:
        SHOTS.mkdir(parents=True, exist_ok=True)
        name = re.sub(r'[^\w.-]+', '_', request.node.name)
        page.screenshot(path=str(SHOTS / f'FAILED_{name}.png'), full_page=True)


@pytest.fixture
def base_url(live_server):
    return live_server.url
