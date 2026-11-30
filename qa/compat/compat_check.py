"""Проверка вёрстки и совместимости: страницы × профили устройств/браузеров.
Профили Chromium есть всегда; Firefox и WebKit добавляются автоматически, если установлены
(`playwright install firefox webkit`). Результат: qa/results/compat.json, compat.md, скриншоты в qa/results/compat/.

  python qa/compat/compat_check.py http://127.0.0.1:8000
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000').rstrip('/')
OUT = Path(__file__).resolve().parents[1] / 'results'
SHOTS = OUT / 'compat'
PAGES = [('Главная', '/'), ('Каталог', '/cars/'), ('Карточка авто', '/cars/1/'), ('Корзина', '/cart/'), ('Вход', '/users/login/'),
         ('Регистрация', '/users/register/')]
# сторонние ресурсы (шрифты, CDN, карта) недоступны в песочнице; promo.mp4 в iframe/embed Chromium без кодека H.264 "скачивает" — это среда, а не дефект
EXTERNAL = ('promo.mp4', 'openstreetmap.org', 'fonts.googleapis.com', 'fonts.gstatic.com', 'cdn.jsdelivr.net', 'api.exchangerate', 'randomuser')

JS_CHECKS = """() => {
  const de = document.documentElement;
  const overflow = de.scrollWidth - de.clientWidth;
  const imgs = [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.src).map(i => i.src);
  const small = [...document.querySelectorAll('a, button, input:not([type=hidden]), select, textarea')]
      .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (r.width < 24 || r.height < 24)
        && !e.closest('[hidden]') && getComputedStyle(e).visibility !== 'hidden'; })
      .map(e => (e.tagName + ' ' + (e.textContent || e.name || '').trim().slice(0, 20))).slice(0, 8);
  const noAlt = [...document.images].filter(i => !i.hasAttribute('alt')).length;
  const h1 = document.querySelectorAll('h1').length;
  const rtl = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.right > de.clientWidth + 1 && r.width > 0 &&
      getComputedStyle(e).position !== 'fixed' && !e.closest('.table-scroll, .banner__track, [hidden], .visually-hidden'); }).length;
  return {overflow, brokenImages: imgs, smallTargets: small, imagesWithoutAlt: noAlt, h1, offscreen: rtl};
}"""


def profiles(p):
    devs = p.devices
    result = [('Chromium · Desktop 1366×768', p.chromium, {'viewport': {'width': 1366, 'height': 768}}),
              ('Chromium · Планшет 768×1024', p.chromium, {'viewport': {'width': 768, 'height': 1024}}),
              ('Chromium · iPhone 13 (эмуляция)', p.chromium, {k: v for k, v in devs['iPhone 13'].items() if k != 'default_browser_type'}),
              ('Chromium · Pixel 7 (эмуляция)', p.chromium, {k: v for k, v in devs['Pixel 7'].items() if k != 'default_browser_type'})]
    for name, engine in (('Firefox', p.firefox), ('WebKit (Safari)', p.webkit)):
        try:
            path = Path(engine.executable_path)
            if path.exists():
                result.append((f'{name} · Desktop 1366×768', engine, {'viewport': {'width': 1366, 'height': 768}}))
        except Exception:   # noqa: BLE001
            pass
    return result


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as p:
        for pname, engine, ctx_args in profiles(p):
            browser = engine.launch()
            ctx = browser.new_context(locale='ru-RU', **ctx_args)
            # окно «Укажите дату рождения» (age-gate) закрывает страницу — отвечаем на него заранее
            ctx.add_init_script("try { sessionStorage.setItem('rentcar-age-ok', '1'); } catch (e) {}")
            for title, path in PAGES:
                page = ctx.new_page()
                errors, bad = [], []
                page.on('console', lambda m, e=errors: m.type == 'error' and e.append(m.text))
                page.on('pageerror', lambda x, e=errors: e.append(str(x)))
                page.on('response', lambda r, b=bad: r.status >= 400 and b.append(f'{r.status} {r.url}'))
                page.on('requestfailed', lambda r, b=bad: b.append(f'FAILED {r.url}'))
                resp = page.goto(BASE + path, wait_until='load')
                page.wait_for_timeout(300)
                data = page.evaluate(JS_CHECKS)
                own_bad = [x for x in bad if not any(h in x for h in EXTERNAL)]
                own_err = [x for x in errors if not any(h in x for h in EXTERNAL) and 'ERR_' not in x and 'Failed to load resource' not in x]
                slug = ''.join(c if c.isalnum() else '_' for c in pname)[:28] + '__' + (path.strip('/').replace('/', '_') or 'home')
                shot = SHOTS / f'{slug}.jpg'
                page.screenshot(path=str(shot), full_page=True, type='jpeg', quality=55)
                rows.append({'profile': pname, 'page': title, 'path': path, 'status': resp.status if resp else None,
                             'overflow_px': data['overflow'], 'broken_images': data['brokenImages'], 'small_targets': data['smallTargets'],
                             'img_without_alt': data['imagesWithoutAlt'], 'h1': data['h1'], 'offscreen': data['offscreen'],
                             'console_errors': own_err, 'bad_responses': own_bad, 'screenshot': shot.name})
                page.close()
            browser.close()
    (OUT / 'compat.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    profs = list(dict.fromkeys(r['profile'] for r in rows))
    checks = [('HTTP 200, нет 4xx/5xx и сбойных запросов', lambda r: r['status'] == 200 and not r['bad_responses']),
              ('Нет ошибок в консоли', lambda r: not r['console_errors']),
              ('Нет горизонтальной прокрутки страницы', lambda r: r['overflow_px'] <= 1),
              ('Нет элементов за правым краем', lambda r: r['offscreen'] == 0),
              ('Все изображения загружены', lambda r: not r['broken_images']),
              ('Ровно один h1', lambda r: r['h1'] == 1)]
    lines = ['# Совместимость и вёрстка — результаты прогона', '', f'Сервер: `{BASE}`, страниц: {len(PAGES)}, профилей: {len(profs)}.', '',
             '| Проверка | ' + ' | '.join(profs) + ' |', '|---|' + '---|' * len(profs)]
    for label, fn in checks:
        cells = []
        for pr in profs:
            sub = [r for r in rows if r['profile'] == pr]
            bad = [r['page'] for r in sub if not fn(r)]
            cells.append('✔' if not bad else '✘ ' + ', '.join(bad))
        lines.append(f'| {label} | ' + ' | '.join(cells) + ' |')
    lines += ['', 'Не проверялись в этой среде (браузер не установлен): ' +
              (', '.join(n for n in ('Firefox', 'WebKit (Safari)') if not any(pr.startswith(n) for pr in profs)) or '—')]
    (OUT / 'compat.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
