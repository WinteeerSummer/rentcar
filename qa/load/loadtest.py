"""Нагрузочное тестирование без внешних инструментов (потоки + requests).
Профиль: N виртуальных пользователей, каждый в цикле выполняет сценарий «посетитель» с паузой think-time.
Ступенчатый рост: для каждой ступени — своё число пользователей, прогрев, измерение.

  python qa/load/loadtest.py http://127.0.0.1:8000 --steps 1,5,10,20,40,80 --duration 20 --out qa/results/load_load.csv
Критерии: p95 <= 1000 мс, доля ошибок <= 1 % (из НФТ).
"""
import argparse
import csv
import random
import statistics
import threading
import time

import requests

SCENARIO = [  # (вес, путь) — типовое поведение посетителя
    (30, '/'), (30, '/cars/'), (20, '/cars/{car}/'), (8, '/cars/?q=Audi'), (6, '/faq/'), (4, '/contacts/api/employees/'), (2, '/news/'),
]
PATHS = [p for w, p in SCENARIO for _ in range(w)]


def worker(base, stop_at, think, results, lock, car_ids):
    s = requests.Session()
    local = []
    while time.time() < stop_at:
        path = random.choice(PATHS).replace('{car}', str(random.choice(car_ids)))
        started = time.perf_counter()
        try:
            r = s.get(base + path, timeout=30)
            ok = r.status_code == 200
        except requests.RequestException:
            ok = False
        local.append(((time.perf_counter() - started) * 1000, ok))
        time.sleep(random.uniform(think * 0.5, think * 1.5))
    with lock:
        results.extend(local)


def percentile(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * q))] if values else 0


def run_step(base, users, duration, think, car_ids):
    results, lock = [], threading.Lock()
    stop_at = time.time() + duration
    threads = [threading.Thread(target=worker, args=(base, stop_at, think, results, lock, car_ids)) for _ in range(users)]
    started = time.time()
    for t in threads:
        t.start()
        time.sleep(min(0.05, 2.0 / max(users, 1)))   # плавный старт, без «залпа»
    for t in threads:
        t.join()
    elapsed = time.time() - started
    times = [ms for ms, ok in results]
    errors = sum(1 for _, ok in results if not ok)
    return {'users': users, 'requests': len(results), 'rps': round(len(results) / elapsed, 1),
            'avg_ms': round(statistics.mean(times)) if times else 0, 'p50_ms': round(percentile(times, 0.50)),
            'p95_ms': round(percentile(times, 0.95)), 'p99_ms': round(percentile(times, 0.99)), 'max_ms': round(max(times)) if times else 0,
            'errors': errors, 'error_rate_pct': round(100 * errors / len(results), 2) if results else 100.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('--steps', default='1,5,10,20,40')
    ap.add_argument('--duration', type=int, default=20)
    ap.add_argument('--think', type=float, default=0.5)
    ap.add_argument('--cars', default='1-24')
    ap.add_argument('--out', default='qa/results/load.csv')
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.cars.split('-'))
    car_ids = list(range(lo, hi + 1))
    base = a.base.rstrip('/')
    rows = []
    for users in (int(x) for x in a.steps.split(',')):
        requests.get(base + '/', timeout=30)
        row = run_step(base, users, a.duration, a.think, car_ids)
        rows.append(row)
        print(row, flush=True)
        time.sleep(3)   # пауза между ступенями
    with open(a.out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
