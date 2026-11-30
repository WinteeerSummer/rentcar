"""Воспроизведение коллекции на Python (requests): те же запросы и те же проверки, что в Postman.
Нужен, когда Postman/newman недоступны; результат — qa/results/api_report.json и api_report.md.

  python qa/postman/replay.py http://127.0.0.1:8000
"""
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / 'results'


def get_path(data, dotted):
    for part in dotted.split('.'):
        if not isinstance(data, dict) or part not in data:
            return None
        data = data[part]
    return data


def run(base):
    session = requests.Session()
    variables = {'today': date.today().isoformat(), 'car_id': '1', 'rental_id': '1', 'base_url': base, '$timestamp': str(int(time.time()))}
    results = []

    def sub(text):
        return re.sub(r'\{\{([\w$]+)\}\}', lambda m: str(variables.get(m.group(1), m.group(0))), text) if isinstance(text, str) else text

    for folder, requests_ in spec.FOLDERS:
        for r in requests_:
            headers = {'Referer': base + '/'}
            if r['method'] == 'POST' and not r.get('no_csrf'):
                headers['X-CSRFToken'] = session.cookies.get('csrftoken', '')
            kwargs = dict(headers=headers, allow_redirects=r.get('follow', True), timeout=30)
            if r.get('json') is not None:
                kwargs['json'] = r['json']
            elif r.get('form') is not None:
                kwargs['data'] = {k: sub(v) for k, v in r['form'].items()}
            started = time.perf_counter()
            response = session.request(r['method'], base + sub(r['path']), **kwargs)
            elapsed = (time.perf_counter() - started) * 1000
            text = response.text if 'image' not in response.headers.get('Content-Type', '') else ''
            checks = []
            for t in r['tests']:
                kind = t[0]
                ok, label = False, kind
                try:
                    if kind == 'status':
                        ok, label = response.status_code == t[1], f'Код ответа {t[1]}'
                    elif kind == 'has':
                        ok, label = t[1] in text, f'Тело содержит «{t[1]}»'
                    elif kind == 'not_has':
                        ok, label = t[1] not in text, f'Тело не содержит «{t[1]}»'
                    elif kind == 'header_re':
                        ok, label = bool(re.search(t[2], response.headers.get(t[1], ''))), f'Заголовок {t[1]} ~ /{t[2]}/'
                    elif kind == 'header_not_re':
                        ok, label = not re.search(t[2], response.headers.get(t[1], '')), f'Заголовок {t[1]} !~ /{t[2]}/'
                    elif kind == 'ctype':
                        ok, label = t[1] in response.headers.get('Content-Type', ''), f'Content-Type содержит {t[1]}'
                    elif kind == 'cookie_set':
                        ok, label = t[1] in session.cookies.get_dict(), f'Установлена cookie {t[1]}'
                    elif kind == 'json_eq':
                        ok, label = get_path(response.json(), t[1]) == t[2], f'JSON: {t[1]} = {t[2]}'
                    elif kind == 'json_has':
                        ok, label = t[1] in json.dumps(response.json(), ensure_ascii=False), f'JSON содержит текст «{t[1]}»'
                    elif kind == 'json_array':
                        ok, label = isinstance(get_path(response.json(), t[1]), list), f'JSON: {t[1]} — массив'
                    elif kind == 'json_has_key':
                        ok, label = get_path(response.json(), t[1]) is not None, f'JSON содержит {t[1]}'
                    elif kind == 'time_lt':
                        ok, label = elapsed < t[1], f'Время ответа < {t[1]} мс'
                    elif kind == 'set_var':
                        m = re.search(t[2], text)
                        ok, label = bool(m), f'Связывание: {t[1]} из тела ответа'
                        if m:
                            variables[t[1]] = m.group(1)
                    elif kind == 'set_var_json':
                        value = get_path(response.json(), t[2])
                        ok, label = value is not None, f'Связывание: {t[1]} из JSON'
                        if value is not None:
                            variables[t[1]] = str(value)
                except Exception as error:   # noqa: BLE001 — ошибка разбора = непройденная проверка
                    label += f' ({type(error).__name__})'
                checks.append({'check': label, 'ok': bool(ok)})
            results.append({'folder': folder, 'id': r['id'], 'name': r['name'], 'method': r['method'], 'path': sub(r['path']),
                            'status': response.status_code, 'ms': round(elapsed), 'checks': checks,
                            'ok': all(c['ok'] for c in checks), 'defect': r['name'].startswith('[DEF')})
    return results


def write_reports(results, base):
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / 'api_report.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    total = sum(len(r['checks']) for r in results)
    passed = sum(c['ok'] for r in results for c in r['checks'])
    regular = [r for r in results if not r['defect']]
    lines = ['# Отчёт прогона API-коллекции', '', f'Сервер: `{base}`. Запросов: {len(results)}, проверок: {total}, '
             f'успешных: {passed}, неуспешных: {total - passed}.',
             f'Без раздела «Известные дефекты»: запросов {len(regular)}, все проверки успешны: '
             f'{"да" if all(r["ok"] for r in regular) else "НЕТ"}.', '',
             '| ID | Запрос | Код | мс | Результат |', '|---|---|---|---|---|']
    for r in results:
        mark = 'PASS' if r['ok'] else ('FAIL (известный дефект)' if r['defect'] else 'FAIL')
        lines.append(f"| {r['id']} | {r['name']} | {r['status']} | {r['ms']} | {mark} |")
        for c in r['checks']:
            if not c['ok']:
                lines.append(f"|  | ↳ не выполнено: {c['check']} | | | |")
    (RESULTS / 'api_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return passed, total, regular


if __name__ == '__main__':
    base_url = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000').rstrip('/')
    res = run(base_url)
    passed, total, regular = write_reports(res, base_url)
    bad = [r for r in regular if not r['ok']]
    print(f'проверок {passed}/{total}; запросов с ошибками вне раздела дефектов: {len(bad)}')
    for r in bad:
        print('  FAIL', r['id'], r['name'], [c['check'] for c in r['checks'] if not c['ok']])
    sys.exit(1 if bad else 0)
