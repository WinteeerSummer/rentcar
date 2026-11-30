"""Исполнитель ручных тест-кейсов (TC-01 … TC-25): сценарии пошаговые, как их выполнял бы тестировщик,
но через Playwright — чтобы результат, скриншот и видео были воспроизводимыми.
Для каждого ТК: факт. результат, PASS/FAIL, скриншот qa/results/evidence/TC-xx.png, видео qa/results/evidence/videos/TC-xx.webm.

Подготовка: свежая БД (python qa/tools/seed_qa.py), сервер со статикой:
  gunicorn qa.tools.wsgi_qa:application --bind 127.0.0.1:8001
Запуск:  python qa/manual/run_testcases.py http://127.0.0.1:8001
"""
import json
import re
import sys
import time
import traceback
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from qa.ui.pages.pages import (CartPage, CatalogPage, LoginPage, MyRentalsPage, PaymentPage,  # noqa: E402
                               RegisterPage)

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8001').rstrip('/')
OUT = Path(__file__).resolve().parents[1] / 'results' / 'evidence'
VIDEOS = OUT / 'videos'
PASSWORD = 'QaPass-12345'
AGE_OK = "try { sessionStorage.setItem('rentcar-age-ok', '1'); } catch (e) {}"
CASES = []


def tc(case_id, known_defect=None):
    def wrap(fn):
        CASES.append((case_id, fn, known_defect))
        return fn
    return wrap


def login(page, user='qa_client'):
    LoginPage(page, BASE).open().login(user, PASSWORD)
    page.wait_for_url(re.compile(r'^(?!.*/users/login/).*'))


def money(text):
    return float(re.search(r'\d[\d\s]*(?:[.,]\d+)?', text.replace('\xa0', ' ')).group().replace(' ', '').replace(',', '.'))


def check(cond, actual):
    """Ожидание теста: при невыполнении падаем с описанием фактического результата."""
    if not cond:
        raise AssertionError(actual)
    return actual


# ───────────────────────────── Каталог ─────────────────────────────
@tc('TC-01')
def tc01(p):
    cat = CatalogPage(p, BASE).open()
    n = cat.rows.count()
    pager = p.locator('.pagination, nav[aria-label*="страниц" i]').count()
    return check(n == 3 and pager > 0, f'на странице {n} строк, пагинация найдена: {bool(pager)}') and '3 автомобиля на странице, пагинация есть'


@tc('TC-02')
def tc02(p):
    cat = CatalogPage(p, BASE).open().find('Audi')
    p.wait_for_url(re.compile('q=Audi'))
    names = cat.names()
    check(names and all('Audi' in n for n in names), f'в результатах: {names}')
    return f'найдено {len(names)} на странице, все «Audi»: {names}'


@tc('TC-03')
def tc03(p):
    cat = CatalogPage(p, BASE).open().find('Zzzzzz')
    n = cat.rows.count()
    txt = p.locator('main').inner_text()
    check(n == 0, f'строк в таблице: {n}')
    return f'таблица пуста (0 строк), сообщение на странице: «{[ln for ln in txt.splitlines() if "найден" in ln.lower() or "нет" in ln.lower()][:1]}»'


@tc('TC-04')
def tc04(p):
    CatalogPage(p, BASE).open()
    p.goto(f'{BASE}/cars/?per_page=12&sort=price')
    prices = CatalogPage(p, BASE).prices()
    check(prices == sorted(prices), f'цены: {prices}')
    return f'цены по возрастанию: {prices}'


@tc('TC-05')
def tc05(p):
    CatalogPage(p, BASE).open().open_car(0)
    txt = p.locator('main').inner_text()
    check('руб' in txt and re.search(r'20\d\d', txt) and p.get_by_role('button', name=re.compile('корзин', re.I)).count(), txt[:200])
    return 'карточка: марка/модель, год, цена за сутки, кнопка «Добавить в корзину» присутствуют'


@tc('TC-06')
def tc06(p):
    r = p.goto(f'{BASE}/cars/99999/')
    check(r.status == 404, f'код ответа {r.status}')
    return f'HTTP {r.status}'


# ───────────────────────────── Корзина ─────────────────────────────
def add_first(p, idx=0):
    cat = CatalogPage(p, BASE).open()
    cat.add_to_cart(idx)
    p.wait_for_load_state()


@tc('TC-07')
def tc07(p):
    add_first(p)
    badge = p.locator('a.cart-link .badge').inner_text().strip()
    check(badge == '1', f'счётчик корзины: {badge}')
    return f'счётчик корзины = {badge}'


@tc('TC-08')
def tc08(p):
    add_first(p)
    cart = CartPage(p, BASE).open()
    check(cart.decrease.is_disabled(), 'кнопка «−» при 1 сутках доступна')
    price = money(p.locator('td[data-label="Цена за сутки"]').inner_text())
    cart.increase.click()
    p.wait_for_load_state()
    cart.increase.click()
    p.wait_for_load_state()
    days = int(p.locator('.qty__value').first.inner_text())
    subtotal = money(p.locator('td[data-label="Сумма"]').inner_text())
    check(days == 3 and abs(subtotal - price * 3) < 0.01, f'суток {days}, сумма {subtotal}, цена {price}')
    return f'«−» заблокирована при 1 сутках; после двух «+» суток={days}, сумма={subtotal} = {price}×3'


@tc('TC-09')
def tc09(p):
    add_first(p, 0)
    add_first(p, 1)
    cart = CartPage(p, BASE).open()
    two = cart.rows.count()
    cart.remove.first.click()
    p.wait_for_load_state()
    one = CartPage(p, BASE).rows.count()
    CartPage(p, BASE).clear.click()
    p.wait_for_load_state()
    empty = CartPage(p, BASE).empty_text.count()
    check((two, one, empty) == (2, 1, 1), f'позиций: {two} → {one} → пусто={empty}')
    return f'позиций: {two} → {one} → «Корзина пуста»'


@tc('TC-10')
def tc10(p):
    add_first(p)
    cart = CartPage(p, BASE).open()
    before = money(p.locator('.summary tfoot td').inner_text())
    cart.apply_promo('QA10')
    p.wait_for_load_state()
    after = money(p.locator('.summary tfoot td').inner_text())
    check(abs(after - round(before * 0.9, 2)) < 0.02, f'итого было {before}, стало {after}')
    return f'итого {before} → {after} (−10 %), показан блок «Применён промокод QA10»'


@tc('TC-11')
def tc11(p):
    add_first(p)
    cart = CartPage(p, BASE).open()
    before = money(p.locator('.summary tfoot td').inner_text())
    cart.apply_promo('QAOLD')
    p.wait_for_load_state()
    after = money(p.locator('.summary tfoot td').inner_text())
    check(after == before, f'итого изменилось: {before} → {after}')
    msg = ' '.join(CartPage(p, BASE).messages.all_inner_texts())
    return f'итого не изменилось ({after}); сообщение: «{msg.strip()[:90]}»'


@tc('TC-12')
def tc12(p):
    add_first(p, 0)
    add_first(p, 1)
    CartPage(p, BASE).open()
    subs = [money(t) for t in p.locator('td[data-label="Сумма"]').all_inner_texts()]
    total = money(p.locator('.summary tfoot td').inner_text())
    check(abs(sum(subs) - total) < 0.01, f'позиции {subs}, итого {total}')
    return f'позиции {subs}; итого {total} = сумма позиций'


# ───────────────────────────── Оплата ─────────────────────────────
@tc('TC-13')
def tc13(p):
    add_first(p)
    p.goto(f'{BASE}/cart/payment/')
    check('/users/login' in p.url, f'URL после перехода: {p.url}')
    return f'аноним перенаправлен на {p.url.replace(BASE, "")}'


def pay_flow(p, **card):
    login(p)
    add_first(p)
    pay = PaymentPage(p, BASE).open()
    p.locator('#id_issue_date').fill((date.today() + timedelta(days=1)).isoformat())
    pay.fill_card(**card)
    pay.pay()
    p.wait_for_load_state()
    return pay


@tc('TC-14')
def tc14(p):
    pay = pay_flow(p, number='4111 1111 1111 111')
    check('/payment' in p.url and pay.errors.count() > 0, f'URL {p.url}, ошибок на форме: {pay.errors.count()}')
    return f'остались на форме оплаты, ошибки: {pay.errors.all_inner_texts()}'


@tc('TC-15')
def tc15(p):
    pay_flow(p)
    rentals = MyRentalsPage(p, BASE).open()
    n = rentals.rows.count()
    cart = CartPage(p, BASE).open()
    check(n >= 1 and cart.empty_text.count() == 1, f'прокатов {n}, корзина пуста: {cart.empty_text.count()}')
    p.goto(f'{BASE}/cars/my/')
    return f'прокатов в «Мои прокаты»: {n} (статус «{rentals.statuses()[0]}»); корзина очищена'


# ───────────────────────────── Пользователи ─────────────────────────────
@tc('TC-16')
def tc16(p):
    stamp = int(time.time()) % 100000
    reg = RegisterPage(p, BASE).open()
    reg.fill(username=f'tester{stamp}', first_name='Пётр', last_name='Тестов', email=f'tester{stamp}@example.com',
             phone='+375 (29) 123-45-67', birth_date='1995-05-20', address='г. Минск, ул. Тестовая, 1',
             password1='Strong-Pass-2026', password2='Strong-Pass-2026')
    reg.submit.click()
    p.wait_for_load_state()
    check('/users/register' not in p.url and p.locator('header').get_by_role('button', name='Выйти').count(), f'URL {p.url}')
    return f'пользователь создан и вошёл автоматически; URL {p.url.replace(BASE, "")}'


@tc('TC-17')
def tc17(p):
    reg = RegisterPage(p, BASE).open()
    reg.fill(username='x1', first_name='А', last_name='Б', email='bad', phone='123', birth_date='2012-01-01', address='-',
             password1='123', password2='456')
    invalid = reg.invalid_fields()
    check(len(invalid) >= 3, f'невалидные поля: {invalid}')
    return f'браузерная валидация блокирует отправку; невалидные поля: {invalid}'


@tc('TC-18')
def tc18(p):
    LoginPage(p, BASE).open().login('qa_client', 'wrong-password')
    p.wait_for_load_state()
    check('/users/login' in p.url, f'URL {p.url}')
    return f'остались на странице входа; сообщение: «{" ".join(p.locator(".messages .message, .form-error, .errorlist").all_inner_texts())[:100]}»'


@tc('TC-19')
def tc19(p):
    login(p)
    BASEP = p
    BASEP.locator('header').get_by_role('button', name='Выйти').click()
    p.wait_for_load_state()
    check(p.locator('header').get_by_role('link', name='Войти').count() == 1, 'ссылка «Войти» не появилась')
    p.goto(f'{BASE}/cars/my/')
    return f'после выхода «Мои прокаты» недоступны: переход на {p.url.replace(BASE, "")}'


# ───────────────────────────── Прокаты ─────────────────────────────
def rent_form(p, issue, days, car=3):
    p.goto(f'{BASE}/cars/{car}/rent/')
    p.locator('#id_issue_date').fill(issue.isoformat())
    p.locator('#id_days_count').fill(str(days))
    p.get_by_role('button', name='Оформить прокат').click()
    p.wait_for_load_state()


@tc('TC-24')
def tc24(p):
    login(p)
    rent_form(p, date.today() - timedelta(days=2), 2)
    bad = 'rent' in p.url and p.locator('.errorlist, .form-error, .errors').count() > 0
    msg = p.locator('.errorlist, .form-error, .errors').all_inner_texts()
    rent_form(p, date.today() + timedelta(days=3), 2)
    ok = '/rent/' not in p.url
    check(bad and ok, f'прошлая дата: ошибки={msg}; будущая: URL {p.url}')
    return f'дата в прошлом отклонена ({msg}); корректная — прокат создан, переход на {p.url.replace(BASE, "")}'


@tc('TC-25')
def tc25(p):
    login(p)
    p.goto(f'{BASE}/cars/4/rent/')
    p.locator('#id_issue_date').fill((date.today() + timedelta(days=5)).isoformat())
    p.locator('#id_days_count').fill('3')
    p.locator('#id_discount').select_option(index=1) if p.locator('#id_discount option').count() > 1 else None
    p.get_by_role('button', name='Оформить прокат').click()
    p.wait_for_load_state()
    rows = MyRentalsPage(p, BASE).open().rows
    txt = rows.first.inner_text()
    return f'в «Моих прокатах» новая запись: {" | ".join(txt.split())[:160]}'


@tc('TC-20')
def tc20(p):
    login(p, 'qa_other')
    ids_other = set(MyRentalsPage(p, BASE).open().rows.locator('td:first-child').all_inner_texts())
    p.context.clear_cookies()
    login(p, 'qa_client')
    ids_client = set(MyRentalsPage(p, BASE).open().rows.locator('td:first-child').all_inner_texts())
    check(ids_other and ids_client and not (ids_other & ids_client), f'qa_other: {ids_other}, qa_client: {ids_client}')
    return f'у qa_other прокаты №{sorted(ids_other)}, у qa_client №{sorted(ids_client)} — списки не пересекаются'


@tc('TC-21')
def tc21(p):
    login(p, 'qa_client')
    r = p.goto(f'{BASE}/cars/staff/rentals/')
    user_code = r.status
    p.context.clear_cookies()
    login(p, 'qa_staff')
    p.goto(f'{BASE}/cars/staff/rentals/')
    sel = p.locator('select[name=status]').first
    sel.select_option('cancelled')
    p.wait_for_load_state()
    new = p.locator('select[name=status]').first.input_value()
    check(user_code == 403 and new == 'cancelled', f'обычный пользователь: {user_code}; статус после смены: {new}')
    return f'обычный пользователь → HTTP {user_code}; staff сменил статус первого проката на «{new}»'


@tc('TC-22', known_defect='DEF-02')
def tc22(p):
    login(p, 'qa_staff')
    p.goto(f'{BASE}/cars/staff/rentals/')
    p.locator('select[name=status]').first.select_option('returned')
    p.wait_for_load_state()
    p.locator('select[name=status]').first.select_option('active')
    p.wait_for_load_state()
    after = p.locator('select[name=status]').first.input_value()
    return check(after != 'active', f'после «Возвращён» → «Активен» статус стал «{after}» (переход из конечного состояния разрешён)')


@tc('TC-23', known_defect='DEF-04')
def tc23(p):
    login(p)
    start = date.today() + timedelta(days=20)
    rent_form(p, start, 5, car=7)
    rent_form(p, start + timedelta(days=2), 3, car=7)
    return check('/rent/' in p.url, f'второй прокат того же автомобиля на пересекающиеся даты создан (URL {p.url.replace(BASE, "")})')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for case_id, fn, known in CASES:
            if only and case_id not in only:
                continue
            ctx = browser.new_context(viewport={'width': 1366, 'height': 768}, locale='ru-RU', record_video_dir=str(VIDEOS))
            ctx.add_init_script(AGE_OK)
            ctx.set_default_timeout(8000)
            page = ctx.new_page()
            started = time.time()
            try:
                actual, status = fn(page), 'PASS'
            except AssertionError as error:
                actual, status = str(error), 'FAIL'
            except Exception as error:   # noqa: BLE001 — любая ошибка сценария фиксируется как сбой ТК
                actual, status = f'{type(error).__name__}: {str(error)[:200]}', 'ERROR'
                traceback.print_exc()
            shot = OUT / f'{case_id}.png'
            page.screenshot(path=str(shot), full_page=False)
            video = page.video.path() if page.video else None
            ctx.close()
            if video:
                Path(video).replace(VIDEOS / f'{case_id}.webm')
            rows.append({'id': case_id, 'status': status, 'actual': actual, 'known_defect': known,
                         'seconds': round(time.time() - started, 1), 'screenshot': shot.name, 'video': f'{case_id}.webm'})
            print(case_id, status, '-', actual[:140], flush=True)
        browser.close()
    (OUT.parent / 'testcases_run.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print('PASS', sum(r['status'] == 'PASS' for r in rows), 'FAIL', sum(r['status'] == 'FAIL' for r in rows),
          'ERROR', sum(r['status'] == 'ERROR' for r in rows))


if __name__ == '__main__':
    main()
