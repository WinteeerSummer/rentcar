"""График «время отклика — число пользователей» и «RPS — число пользователей» по CSV прогонов."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

RES = Path(__file__).resolve().parents[1] / 'results'


def read(*names):
    rows = []
    for n in names:
        p = RES / n
        if p.exists():
            rows += [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(p, encoding='utf-8'))]
    return sorted(rows, key=lambda r: r['users'])


def main():
    before = read('load_baseline.csv', 'load_load.csv', 'load_stress.csv')
    after = read('load_after.csv', 'load_after_stress.csv')
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    for data, label, color, style in ((before, 'до исправления (DEF-12)', '#d1495b', '-o'), (after, 'после (кэш курсов)', '#2a9d8f', '-s')):
        if not data:
            continue
        users = [r['users'] for r in data]
        ax[0].plot(users, [r['p95_ms'] for r in data], style, color=color, label=f'p95, {label}')
        ax[0].plot(users, [r['avg_ms'] for r in data], '--', color=color, alpha=.55, label=f'среднее, {label}')
        ax[1].plot(users, [r['rps'] for r in data], style, color=color, label=label)
    ax[0].axhline(1000, color='#555', ls=':', lw=1)
    ax[0].text(2, 1080, 'порог НФТ: p95 ≤ 1000 мс', color='#555', fontsize=9)
    ax[0].set_xscale('log'); ax[0].set_yscale('log')
    ax[0].set_xlabel('одновременных пользователей'); ax[0].set_ylabel('время отклика, мс (лог. шкала)')
    ax[0].set_title('Время отклика от нагрузки'); ax[0].grid(alpha=.3, which='both'); ax[0].legend(fontsize=8)
    ax[1].set_xscale('log'); ax[1].set_xlabel('одновременных пользователей'); ax[1].set_ylabel('запросов в секунду')
    ax[1].set_title('Пропускная способность (RPS)'); ax[1].grid(alpha=.3, which='both'); ax[1].legend(fontsize=8)
    fig.tight_layout()
    out = RES / 'load_graph.png'
    fig.savefig(out, dpi=130)
    print(out)


if __name__ == '__main__':
    main()
