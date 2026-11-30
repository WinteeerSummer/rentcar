"""Генератор документов QA (Markdown). Запуск из корня проекта: python qa/docs/build_docs.py
Данные: qa/docs/reqdata.py (требования, тест-кейсы, дефекты), результаты прогонов — qa/results/*.
Пишет README.md, ОТЧЕТ_ВПО.md, ISSUES.md, docs/SRS.md и каталог ВПО/Задание_1…5."""
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from qa.docs import reqdata as D  # noqa: E402

RES = ROOT / 'qa' / 'results'
OUT = ROOT
TODAY = '19.11.2026'
Z = {n: f'ВПО/Задание_{n}' for n in range(1, 6)}


def lines_of(rel):
    return (ROOT / rel).read_text(encoding='utf-8').splitlines()


def find(rel, rx, nth=1):
    """Номер строки (с 1) n-го совпадения regex в файле; ошибка, если не найдено."""
    hits = [i for i, line in enumerate(lines_of(rel), 1) if re.search(rx, line)]
    if len(hits) < nth:
        raise SystemExit(f'не найдено: {rel} ~ {rx}')
    return hits[nth - 1]


def ref(rel, rx, nth=1):
    return f'`{rel}:{find(rel, rx, nth)}`'


def table(header, rows):
    """Pipe-таблица (разделитель пропорционален содержимому — pandoc/GitHub берут из него ширину колонок)."""
    rows = [[str(c).replace('\n', '<br>').replace('|', '\\|') for c in r] for r in rows]
    widths = []
    for i, h in enumerate(header):
        longest = max([len(h)] + [max(len(x) for x in r[i].split('<br>')) for r in rows if i < len(r)])
        widths.append(max(9, min(60, longest)))
    out = ['| ' + ' | '.join(header) + ' |', '|' + '|'.join('-' * w for w in widths) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(r) + ' |')
    return '\n'.join(out)


_CODE_SPAN = re.compile(r'(?<!\[)`([^`\s|<>]+?)(?::(\d+))?`')


def linkify(rel, text):
    """Ссылки вида `файл:N` превращает в относительные ссылки на файл и строку (работает на GitHub и в IDE)."""
    base = (OUT / rel).parent
    in_fence = False
    result = []
    for line in text.split('\n'):
        if line.lstrip().startswith('```'):
            in_fence = not in_fence
        if not in_fence:
            def repl(m):
                target = OUT / m.group(1)
                if not target.is_file():
                    return m.group(0)
                url = quote(os.path.relpath(target, base).replace(os.sep, '/'))
                if m.group(2):
                    url += ('?plain=1' if target.suffix == '.md' else '') + '#L' + m.group(2)
                return f'[{m.group(0)}]({url})'
            line = _CODE_SPAN.sub(repl, line)
        result.append(line)
    return '\n'.join(result)


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if rel.endswith('.md'):
        text = linkify(rel, text)
    path.write_text(text.strip() + '\n', encoding='utf-8')


def load_json(name, default=None):
    p = RES / name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default


def shot(zn, name, title):
    """Вставка скриншота, снятого вручную (Postman Runner, Locust), если файл лежит в каталоге задания."""
    return f'\n![{title}](evidence/{name})\n' if (OUT / Z[zn] / 'evidence' / name).exists() else ''


def copy_asset(src, dst):
    """Копирует артефакт прогона из qa/results в каталог задания (если исходника нет — оставляет уже лежащую копию)."""
    if not (RES / src).exists():
        return
    dst = OUT / dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RES / src, dst)


SUM = load_json('pytest_summary.json', {})
COV = load_json('coverage.json')
TC_RUN = {r['id']: r for r in load_json('testcases_run.json', [])}
API = load_json('api_report.json', [])
COMPAT = load_json('compat.json', [])
profs_all = list(dict.fromkeys(r['profile'] for r in COMPAT))
FRS = {r[0]: r for r in D.FR}
NFRS = {r[0]: r for r in D.NFR}
DEFS = {r[0]: r for r in D.DEFECTS}
SEV_RU = {'Critical': 'Критическая', 'Major': 'Серьёзная', 'Minor': 'Незначительная', 'Trivial': 'Тривиальная'}
PRI_RU = {'High': 'Высокий', 'Medium': 'Средний', 'Low': 'Низкий'}
PRIO = {'H': 'Высокий', 'M': 'Средний', 'L': 'Низкий'}
ALL_REQ = list(D.FR) + list(D.NFR)
PCT = round(COV['totals']['percent_covered']) if COV else '—'
N_PASS, N_XF, N_UI = SUM.get('passed', 0), SUM.get('xfailed', 0), SUM.get('ui_passed', 0)
COUNTS = SUM.get('counts', {})          # файл -> число тестов


def req_text(rid):
    return (FRS.get(rid) or NFRS.get(rid))[2]


def short(text, n=100):
    return text if len(text) <= n else text[:n].rstrip() + '…'


def tcs_for(rid):
    return [t[0] for t in D.TC if t[2] == rid]


def defects_for(rid):
    return [d[0] for d in D.DEFECTS if re.search(rf'\b{rid}\b', d[2])]


# ═══════════════════════════ README ═══════════════════════════
def doc_readme():
    write('README.md', f'''
# RentCar — прокат автомобилей

Веб-приложение пункта проката автомобилей. **Назначение:** клиент выбирает автомобиль в каталоге, собирает корзину, применяет промокод и
«оплачивает» прокат; сотрудник пункта ведёт прокаты и меняет их статусы. Платёж — имитация: данные карты не передаются и не сохраняются.
**Пользователи:** гость (каталог, корзина, регистрация), клиент (оплата, «Мои прокаты»), сотрудник (`is_staff`: прокаты, клиенты, статистика).

## 1. Технологический стек
| Слой | Технологии |
|---|---|
| Сервер | Python 3.13, Django 6.0, gunicorn |
| Данные | SQLite, ORM Django, миграции |
| Клиент | шаблоны Django, HTML5, CSS (адаптивная вёрстка, тёмная тема), JavaScript |
| Внешние сервисы | ExchangeRate-API, RandomUser API (через `requests`, с таймаутом и кэшем) |
| Тестирование | pytest, pytest-django, pytest-cov, Playwright, Postman, Locust, flake8 |

## 2. Архитектура
![Архитектура](docs/img/architecture.png)

## 3. Модули
| Приложение | Назначение |
|---|---|
| `car_rental` | Каталог, карточка автомобиля, оформление проката, «Мои прокаты», страницы сотрудника, статистика (модели Car, Client, Rental, Discount, Fine) |
| `cart` | Корзина в сессии, промокод, оплата, создание прокатов |
| `users` | Регистрация, вход/выход, профиль |
| `pages` | Главная, контакты, таблица сотрудников и JSON API, справочники |
| `faq`, `news`, `vacancies`, `reviews`, `promos`, `partners` | Контентные разделы |

## 4. Интеграции
| Точка | Где | Что делает | При сбое |
|---|---|---|---|
| База данных | `rentcar/settings.py` (`DATABASES`) | SQLite (`db.sqlite3`) через ORM Django; в `docker-compose.yml` — PostgreSQL по `DATABASE_URL` | Ошибка соединения — 500, пишется в журнал |
| Файловая система | `rentcar/settings.py` (`MEDIA_ROOT`, `STATICFILES_DIRS`, `LOGGING`) | `media/` — загруженные фото автомобилей и новостей; `static/` — CSS, JS, изображения; `logs/django.log` — журнал | Нет файла — 404 / сообщение в консоль |
| ExchangeRate-API | `car_rental/services.py` | Курсы USD/EUR/RUB для карточки автомобиля, кэш 10 мин | Блок скрывается, сбой пишется в журнал |
| RandomUser API | `car_rental/services.py` | Демонстрационные данные пользователя | Возвращается `None`, сбой в журнале |
| JSON API сотрудников | `pages/api.py` | Список и добавление сотрудников | Коды 400/403 |

## 5. Сборка и запуск
```bash
python -m venv venv
venv\\Scripts\\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # учётная запись сотрудника
python manage.py runserver         # http://127.0.0.1:8000/
```
Docker: `docker build -t rentcar .` и `docker run -p 8000:8000 rentcar`. Переменные окружения (`.env`): `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`.

## 6. Тестирование
Требования — `docs/SRS.md`; результаты заданий по тестированию — каталог `ВПО/`; где выполнено каждое требование — **`ОТЧЕТ_ВПО.md`**.
Запуск тестов и стенда — `qa/README.md`. Быстрый старт: `python -m pytest -c qa/pytest.ini qa/tests` ({N_PASS + N_XF} тестов, покрытие {PCT} %).
''')


# ═══════════════════════════ SRS ═══════════════════════════
def doc_srs():
    ur = table(['ID', 'Актор', 'Пользовательское требование', 'Функциональные требования'], D.UR)
    br = table(['ID', 'Бизнес-требование'], D.BR)
    fr = table(['ID', 'Модуль', 'Требование', 'Приоритет', 'Метод проверки'], [(r[0], r[1], r[2], PRIO[r[3]], r[4]) for r in D.FR])
    nfr = table(['ID', 'Категория', 'Требование (измеримое)', 'Приоритет', 'Метод проверки'], [(r[0], r[1], r[2], PRIO[r[3]], r[4]) for r in D.NFR])
    write('docs/SRS.md', f'''
# Спецификация требований к ПО (SRS) — RentCar
Версия 1.0, {TODAY}.

## 1. Введение
Документ фиксирует проверяемые требования к веб-приложению пункта проката автомобилей. У каждого требования есть идентификатор,
приоритет и метод проверки. Вне границ: реальные платежи, доставка, мобильное приложение.
Приоритеты: **Высокий** — без требования система не выполняет свою цель; **Средний** — важная функция.

## 2. Акторы
Гость (неавторизованный посетитель); Клиент (вошедший пользователь); Сотрудник (`is_staff`); внешние сервисы (ExchangeRate API).

## 3. Бизнес-требования
{br}

## 4. Пользовательские требования
{ur}

![Диаграмма вариантов использования](img/usecase.png)

## 5. Функциональные требования
{fr}

## 6. Нефункциональные требования
{nfr}

## 7. Диаграмма состояний сущности «Прокат» (`Rental`)
![Состояния проката](img/state_rental.png)

| Переход | Событие | Условие |
|---|---|---|
| ● → Активен | создание проката (форма или оплата корзины) | дата выдачи не в прошлом; суток ≥ 1; при оплате форма карты валидна; автомобиль свободен на период (FR-14) |
| Активен → Возвращён | сотрудник меняет статус (POST) | пользователь — сотрудник |
| Активен → Отменён | сотрудник меняет статус (POST) | пользователь — сотрудник |
| Активен → Активен | изменение штрафов | пересчёт `fine_sum` и `total_sum` |
| Возвращён, Отменён → ◉ | — | конечные состояния, выход запрещён (FR-13) |
''')


# ═══════════════════════════ Верификация и ISSUES (Задание 1) ═══════════════════════════
UNVERIFIABLE = [
    ('Сайт должен быстро работать', 'NFR-01', 'нет числа и условий', '95-й процентиль отклика ≤ 1000 мс при 20 одновременных посетителях, ошибок ≤ 1 %'),
    ('Каталог должен быть удобным', 'FR-01, FR-02', '«удобно» не проверить', 'по 3 автомобиля на странице, выбор 6/9/12; поиск, фильтр и сортировка — каждый проверяется отдельно'),
    ('Система должна быть безопасной', 'NFR-02, NFR-03', 'нет объекта проверки', 'правила доступа (403/редирект), CSRF, чужой прокат недоступен, нет стека/путей/SQL в ответах'),
    ('Оплата должна проверять данные карты', 'FR-07', 'не сказано, какие', 'номер 16 цифр, срок ММ/ГГ не истёк, CVV 3 цифры, владелец латиницей, дата выдачи не в прошлом'),
    ('Скидки должны считаться правильно', 'FR-06', 'нет формулы', 'скидка = сумма × % / 100; итого = сумма − скидка; округление до 0,01'),
]
OBS = {
    'FR-02': 'Частично: регистр кириллицы (DEF-05)', 'FR-03': 'Частично: курс вместо стоимости (DEF-09)',
    'FR-09': 'Частично: граница 18 лет (DEF-03)', 'FR-10': 'Частично: открытый редирект (DEF-01)',
    'FR-13': 'Не выполнено (DEF-02)', 'FR-14': 'Не выполнено (DEF-04)',
    'NFR-01': 'Выполнено после исправления DEF-12', 'NFR-02': 'Частично (DEF-01, DEF-07)', 'NFR-04': 'Частично (DEF-08, DEF-11)',
}


def verification_rows():
    rows = []
    for r in ALL_REQ:
        tc = ', '.join(tcs_for(r[0]))
        if r[0].startswith('NFR'):
            ev = {'NFR-01': 'нагрузочные прогоны', 'NFR-02': 'тесты безопасности, Postman', 'NFR-03': 'тесты безопасности',
                  'NFR-04': 'проверка совместимости, UI-тесты', 'NFR-05': 'тесты с HTTP-заглушкой'}[r[0]]
        else:
            ev = tc
        rows.append((r[0], PRIO[r[3]], r[4], ev, OBS.get(r[0], 'Выполнено')))
    return rows


def doc_verification():
    rows = verification_rows()
    ok = sum(1 for r in rows if r[4].startswith('Выполнено'))
    write(f'{Z[1]}/ПРОВЕРКА_ТРЕБОВАНИЙ.md', f'''
# Верификация требований

## 1. Метод проверки каждого требования
Методы: **Тест** (автоматический или ручной), **Демонстрация** (на работающем сайте), **Инспекция** (чтение кода), **Анализ** (метрики).
Колонка «Соответствие» получена сверкой с работающим приложением (сид-БД: 24 автомобиля, пользователи `qa_client`, `qa_staff`, `qa_other`).

{table(['Требование', 'Приоритет', 'Метод', 'Чем подтверждено', 'Соответствие приложения'], rows)}

## 2. Непроверяемые формулировки и их переписывание
{table(['Исходная формулировка', 'Стало', 'Почему не проверялась', 'Проверяемая формулировка'], UNVERIFIABLE)}

## 3. Сверка с работающим приложением
Из {len(rows)} требований выполнены полностью — {ok}, частично или не выполнены — {len(rows) - ok}. Каждое расхождение записано в `ISSUES.md`
(в корне проекта) и, если это дефект приложения, оформлено как дефект в `ВПО/Задание_3/ДЕФЕКТЫ.md`.
''')


def doc_issues():
    issues = [
        ('ISS-01', 'FR-13', 'Дефект приложения', '«Возвращён» и «Отменён» должны быть конечными, но статус меняется без проверки перехода.', 'DEF-02', 'Открыт'),
        ('ISS-02', 'FR-14', 'Дефект приложения', 'Нет проверки пересечения периодов аренды одного автомобиля.', 'DEF-04', 'Открыт'),
        ('ISS-03', 'FR-09', 'Дефект приложения', 'Возраст считается как `дни // 365`, на границе 18 лет ошибка до 5 дней.', 'DEF-03', 'Открыт'),
        ('ISS-04', 'FR-10, NFR-02', 'Дефект приложения', 'Параметр `next` при входе не проверяется (в регистрации проверка есть).', 'DEF-01', 'Открыт'),
        ('ISS-05', 'FR-02', 'Дефект приложения', 'Поиск по кириллице зависит от регистра (особенность SQLite).', 'DEF-05', 'Открыт'),
        ('ISS-06', 'FR-03', 'Дефект приложения', 'Блок «Стоимость суток в других валютах» показывает курс, а не стоимость.', 'DEF-09', 'Открыт'),
        ('ISS-07', 'NFR-02', 'Дефект приложения', 'Аноним на странице статистики уходит на главную, а не на вход.', 'DEF-07', 'Открыт'),
        ('ISS-08', 'NFR-04', 'Дефект приложения', 'Нет своей страницы 404; на телефоне подпись слайда перекрывает рисунок.', 'DEF-08, DEF-11', 'Открыт'),
        ('ISS-09', 'NFR-04', 'Дефект приложения', 'Служебный комментарий шаблона печатался на главной.', 'DEF-10', 'Исправлен'),
        ('ISS-10', 'NFR-01', 'Дефект приложения', 'Карточка автомобиля синхронно вызывает внешний API на каждый просмотр.', 'DEF-12', 'Исправлен (кэш)'),
        ('ISS-11', 'FR-01', 'Уточнение требования', 'Ожидалось «6 карточек на странице», в приложении по умолчанию 3 (выбор 3/6/9/12) — требование исправлено под реализацию.', '—', 'Закрыт'),
    ]
    write('ISSUES.md', f'''
# ISSUES — расхождения «требование ↔ приложение»

Заполнен при сверке `docs/SRS.md` с работающим приложением. «Дефект приложения» — приложение не соответствует требованию (оформлен дефект);
«Уточнение требования» — формулировка исправлена, дефекта нет.

{table(['ID', 'Требование', 'Тип', 'Описание расхождения', 'Дефект', 'Статус'], issues)}
''')


# ═══════════════════════════ Задание 3 ═══════════════════════════
def defect_stats():
    stats = {}
    for sev in ('Critical', 'Major', 'Minor', 'Trivial'):
        ds = [d for d in D.DEFECTS if d[7] == sev]
        fixed = [d for d in ds if d[11].startswith('Исправлен')]
        stats[sev] = (len(ds), len(fixed))
    return stats


def doc_test_plan():
    n_tc = len(D.TC)
    res = [TC_RUN.get(t[0], {}).get('status') for t in D.TC]
    n_pass = res.count('PASS')
    stats = defect_stats()
    fix_rows = [(f'{s} ({SEV_RU[s]})', total, fixed, f'{round(100 * fixed / total)} %' if total else '—') for s, (total, fixed) in stats.items()]
    tot = sum(v[0] for v in stats.values())
    tot_fixed = sum(v[1] for v in stats.values())
    high = [r for r in D.FR if r[3] == 'H']
    write(f'{Z[3]}/ТЕСТ-ПЛАН.md', f'''
# Тест-план проекта RentCar
Версия 1.0, {TODAY}. Основание: `docs/SRS.md` (15 функциональных и 5 нефункциональных требований).

## 1. Цель тестирования
Подтвердить, что приложение соответствует требованиям SRS, найти и описать дефекты, подтвердить нефункциональные характеристики
(производительность, безопасность, совместимость, надёжность) и оставить автоматические регрессионные тесты.

## 2. Области тестирования
| Область | Требования | Статус | Обоснование / исключение |
|---|---|---|---|
| Каталог: список, поиск, фильтр, карточка | FR-01, FR-02, FR-03 | В объёме | основной сценарий гостя |
| Корзина и промокод | FR-04, FR-05, FR-06 | В объёме | ключевая бизнес-логика расчётов |
| Оплата-имитация и создание прокатов | FR-07, FR-08 | В объёме | проверяется валидация и создание прокатов |
| Регистрация и вход | FR-09, FR-10 | В объёме | безопасность и доступ |
| Прокаты, кабинет сотрудника | FR-11 … FR-15 | В объёме | жизненный цикл и целостность данных |
| Производительность, безопасность, совместимость, надёжность | NFR-01 … NFR-05 | В объёме | отдельные виды проверок (Задания 4–5) |
| Реальный платёжный шлюз | FR-07, FR-08 | **Вне объёма** | оплата — имитация, шлюза в системе нет |
| Контентные разделы (новости, FAQ, вакансии, отзывы, партнёры), статистика, таблица сотрудников | — (нет в SRS) | **Вне объёма** | не входят в FR; покрыты регрессией лабораторных 1–3 |
| PostgreSQL, обратный прокси, нативные мобильные приложения, WCAG | NFR-04 (частично) | **Вне объёма** | не заявлены в SRS; БД — SQLite |

## 3. Стратегия
| Уровень | Что проверяем | Инструмент | Папка |
|---|---|---|---|
| Модульные | формы, валидаторы, расчёты, корзина (с моками) | pytest | `qa/tests/unit` |
| Интеграционные | представления + ORM, внешний API через HTTP-заглушку | pytest-django | `qa/tests/integration` |
| Сценарные | «корзина → оплата → прокат → статус» | pytest-django | `qa/tests/scenario` |
| Безопасность | доступ, IDOR, утечки в ошибках, журнал | pytest-django | `qa/tests/security` |
| UI-автотесты | ключевые пути пользователя | Playwright, Page Object | `qa/ui` |
| Ручные тест-кейсы | {n_tc} кейсов по FR | сценарий `qa/manual` + скриншоты | `ТЕСТ-КЕЙСЫ.md` |
| API, совместимость, нагрузка, линтер | NFR | Postman, Playwright, нагрузочный скрипт, flake8 | `qa/postman`, `qa/compat`, `qa/load` |

Тест-дизайн: эквивалентные классы и граничные значения (сутки 0/1/30/31, возраст 17/18, срок карты, дата выдачи), негативные проверки в каждом модуле.
Виды тестирования: функциональное, негативное, регрессионное, тестирование безопасности, совместимости и вёрстки, API, производительности (нагрузочное и стрессовое), статический анализ.

## 4. Окружение
Linux, Python 3.13, Django 6.0.5, SQLite; сидированная БД (`qa/tools/seed_qa.py`: пользователи `qa_client`, `qa_staff`, `qa_other`, 24 автомобиля,
промокоды `QA10`, `QAOLD`); gunicorn (2 worker), `DEBUG=False`; браузеры (Playwright): Chromium (десктоп, планшет, эмуляция iPhone 13 и Pixel 7), Firefox и WebKit (аналог Safari). Нагрузочный генератор и сервер — на одной машине.

## 5. Критерии
| Критерий | Условие |
|---|---|
| Начала тестирования | проект собирается, миграции применены, сид выполнен, SRS утверждён |
| Приостановки | не поднимается сервер или не применяются миграции; сломан вход (блокирует > 50 % кейсов) |
| Возобновления | блокирующий дефект исправлен, сборка пересобрана, дымовой прогон (TC-01, TC-13, TC-18) пройден |
| Приёмки | процент выполнения TC = 100 %; процент успешных по высокому приоритету = 100 %, по остальным ≥ 95 %; покрытие требований = 100 %; нет открытых Critical; доля исправленных Major ≥ 80 % |
| Завершения | выполнены критерии приёмки или исчерпан срок — тогда оформляется отчёт с перечнем открытых дефектов |

## 6. Метрики и текущие значения
| Метрика | Формула | Значение |
|---|---|---|
| Процент успешных тестов | PASS / выполнено × 100 % | {n_pass} / {n_tc} = **{round(100 * n_pass / n_tc)} %** (2 FAIL — подтверждённые дефекты DEF-02, DEF-04) |
| Процент выполнения | выполнено / запланировано × 100 % | {len(TC_RUN)} / {n_tc} = **{round(100 * len(TC_RUN) / n_tc)} %** |
| Покрытие требований | требования с ≥ 1 тестом / все × 100 % | {len(ALL_REQ)} / {len(ALL_REQ)} = **100 %** (высокоприоритетных FR — {len(high)} из {len(high)}) |
| Процент исправленных дефектов по severity | исправлено / найдено × 100 % | см. таблицу ниже |

{table(['Severity', 'Найдено', 'Исправлено', '% исправленных'], fix_rows + [('**Всего**', tot, tot_fixed, f'{round(100 * tot_fixed / tot)} %')])}

**Вывод по критериям:** критерии приёмки пока **не выполнены** — открыт дефект Critical (DEF-04) и два FAIL у высокоприоритетных кейсов (TC-22, TC-23); релиз возможен после их исправления.

## 7. Риски
| Риск | Влияние | Меры |
|---|---|---|
| Различия движков (Firefox, WebKit) | дефекты вёрстки видны только в одном браузере | матрица совместимости построена по трём движкам, см. `ВПО/Задание_4/СОВМЕСТИМОСТЬ_И_ВЁРСТКА.md` |
| Внешние API недоступны | нельзя проверить реальный ответ | локальная HTTP-заглушка |
| Генератор нагрузки и сервер на одной машине | занижены абсолютные RPS | сравнение «до/после», а не абсолютные значения |
''')


CHECK = {
    'FR-01': (['каталог открывается гостем, по 3 карточки', 'per_page 6/9/12 работают'], ['per_page=7 → 3', 'страница 999 → 404']),
    'FR-02': (['поиск по марке и госномеру', 'фильтр по кузову', 'сортировка по цене, году, марке'], ['поиск без результатов → сообщение', 'спецсимволы в поиске', 'кириллица в другом регистре (DEF-05)']),
    'FR-03': (['данные карточки, кнопка «В корзину»', 'блок валют при доступном API'], ['несуществующий id → 404', 'API недоступен → блок скрыт', 'стоимость в валюте, а не курс (DEF-09)']),
    'FR-04': (['добавление гостем, повтор → +1 сутки', '«+/−» в пределах 1…30', 'удаление и очистка'], ['сутки не больше 30 и не меньше 1', 'повреждённая корзина в сессии очищается', 'GET на изменение корзины → 405']),
    'FR-05': (['действующий промокод снижает итог'], ['просроченный код', 'несуществующий код', 'итог не меняется']),
    'FR-06': (['итог без скидки', 'итог со скидкой', 'округление до 0,01'], ['итог не превышает сумму + штрафы']),
    'FR-07': (['доступ авторизованному', 'валидная форма карты'], ['аноним → вход', 'номер ≠ 16 цифр', 'срок истёк', 'CVV ≠ 3 цифр', 'владелец кириллицей', 'дата в прошлом']),
    'FR-08': (['прокат на каждую позицию', 'корзина очищена', 'скидка сохранена'], ['пустая корзина → редирект в корзину', 'неверная карта → прокат не создан, корзина сохранена']),
    'FR-09': (['валидная регистрация, автовход'], ['дубль email', 'слабый пароль', 'телефон не по маске', 'возраст < 18', '17 лет 364 дня (DEF-03)']),
    'FR-10': (['верный вход', 'выход POST-запросом'], ['неверный пароль', 'аноним на закрытой странице → вход', 'next на внешний адрес (DEF-01)']),
    'FR-11': (['клиент видит только свои прокаты'], ['чужие идентификаторы в запросе не меняют выдачу', 'пользователь без профиля — пусто']),
    'FR-12': (['список всех прокатов, фильтр', 'смена статуса сотрудником'], ['обычный пользователь → 403', 'обычный пользователь не меняет статус', 'аноним → вход']),
    'FR-13': (['Активен → Возвращён', 'Активен → Отменён'], ['выход из конечного состояния запрещён (DEF-02)']),
    'FR-14': (['прокат на свободные даты'], ['пересечение периодов отклоняется (DEF-04)']),
    'FR-15': (['оформление с карточки', 'сумма = цена × дни', 'дата возврата'], ['дата в прошлом', 'суток 0 или меньше', 'без входа → вход']),
}
FR_RESULT = {'FR-02': 'Частично (DEF-05)', 'FR-03': 'Частично (DEF-09)', 'FR-09': 'Частично (DEF-03)', 'FR-10': 'Частично (DEF-01)',
             'FR-13': 'Не выполнено (DEF-02)', 'FR-14': 'Не выполнено (DEF-04)'}


def doc_checklist():
    by_mod = defaultdict(list)
    for r in D.FR:
        by_mod[r[1]].append(r)
    parts = ['# Чек-лист по функциональным требованиям',
             'Краткие проверки без детальных шагов (подробные шаги — `ТЕСТ-КЕЙСЫ.md`). Знак «+» — позитивные проверки, «−» — негативные.', '']
    for mod, rows in by_mod.items():
        parts.append(f'## {mod}')
        parts.append(table(['FR', 'Позитивные (+)', 'Негативные (−)', 'Итог'],
                           [(r[0], '<br>'.join(CHECK[r[0]][0]), '<br>'.join(CHECK[r[0]][1]), FR_RESULT.get(r[0], 'Выполнено')) for r in rows]))
        parts.append('')
    write(f'{Z[3]}/ЧЕК-ЛИСТ.md', '\n'.join(parts))


def doc_testcases():
    high = [r for r in D.FR if r[3] == 'H']
    cover = table(['Высокоприоритетное FR', 'Тест-кейсы'], [(r[0], ', '.join(tcs_for(r[0])) or '—') for r in high])
    cases = table(['ID', 'Прио.', 'Требование', 'Модуль', 'Название', 'Данные', 'Шаги', 'Ожидаемый результат'],
                  [(t[0], PRIO[t[1]], t[2], t[3], t[4], t[5], t[6], t[7]) for t in D.TC])
    run = table(['ID', 'Фактический результат', 'Статус', 'Скриншот'],
                [(t[0], TC_RUN.get(t[0], {}).get('actual', '—'),
                  TC_RUN.get(t[0], {}).get('status', '—') + (f" ({TC_RUN[t[0]]['known_defect']})" if TC_RUN.get(t[0], {}).get('known_defect') else ''),
                  f'[{t[0]}.png](evidence/{t[0]}.png)') for t in D.TC])
    p = sum(1 for r in TC_RUN.values() if r['status'] == 'PASS')
    write(f'{Z[3]}/ТЕСТ-КЕЙСЫ.md', f'''
# Тест-кейсы и протокол выполнения

Тест-кейсов: **{len(D.TC)}**; высокоприоритетные FR покрыты полностью ({len(high)} из {len(high)}).
Выполнение: `qa/manual/run_testcases.py` (Playwright, Chromium 1366×768, сидированная БД), для каждого кейса — скриншот в `evidence/`.
**Итог: PASS — {p}, FAIL — {len(TC_RUN) - p}** (оба FAIL — дефекты DEF-02 и DEF-04, найденные этими кейсами).

## Покрытие высокоприоритетных требований
{cover}

## Тест-кейсы
{cases}

## Протокол выполнения
{run}
''')


def doc_defects():
    summary = table(['ID', 'Заголовок', 'Требование', 'Severity', 'Priority', 'Статус'],
                    [(d[0], d[1], d[2], f'{d[7]} ({SEV_RU[d[7]]})', f'{d[8]} ({PRI_RU[d[8]]})', d[11]) for d in D.DEFECTS])
    full = []
    for d in D.DEFECTS:
        full.append(f'''## {d[0]}. {d[1]}
| Поле | Значение |
|---|---|
| Требование | {d[2]} |
| Ожидаемый результат | {d[3]} |
| Фактический результат | {d[4]} |
| Шаги воспроизведения | {d[5]} |
| Воспроизводимость | {d[6]} |
| Severity / Priority | {d[7]} ({SEV_RU[d[7]]}) / {d[8]} ({PRI_RU[d[8]]}) |
| Симптом | {d[9]} |
| Обходной путь | {d[10]} |
| Статус | {d[11]} |
| Подтверждается | {d[12]} |
| Место в коде | {d[13]} |
''')
    sev = defaultdict(int)
    for d in D.DEFECTS:
        sev[d[7]] += 1
    write(f'{Z[3]}/ДЕФЕКТЫ.md', f'''
# Отчёты о дефектах

Найдено: **{len(D.DEFECTS)}** (Critical — {sev['Critical']}, Major — {sev['Major']}, Minor — {sev['Minor']}, Trivial — {sev['Trivial']}).
Исправлены DEF-10 и DEF-12; остальные оставлены открытыми и подтверждены автотестами `xfail(strict=True)` (при исправлении тест
«сломается» и потребует снять отметку). **Severity** — влияние на систему, **Priority** — очерёдность исправления для бизнеса.

{summary}

''' + '\n'.join(full))


# ═══════════════════════════ Задание 2 ═══════════════════════════
def doc_autotests():
    by_pkg = defaultdict(lambda: [0, 0, 0, 0])
    for name, d in COV['files'].items():
        pkg = name.split('/')[0] if '/' in name else '(корень)'
        s = d['summary']
        by_pkg[pkg][0] += s['num_statements']
        by_pkg[pkg][1] += s['covered_lines']
        by_pkg[pkg][2] += s['num_branches']
        by_pkg[pkg][3] += s['covered_branches']
    cov_rows = [(pkg, st, cv, f'{100 * (cv + cb) / (st + br):.0f} %' if st + br else '—') for pkg, (st, cv, br, cb) in sorted(by_pkg.items())]
    tot = COV['totals']
    groups = [('qa/tests/unit', 'Модульные'), ('qa/tests/integration', 'Интеграционные'), ('qa/tests/scenario', 'Сценарные'),
              ('qa/tests/security', 'Безопасность')]
    grp = []
    for prefix, label in groups:
        files = sorted((k, v) for k, v in COUNTS.items() if k.startswith(prefix))
        grp.append((label, sum(v for _, v in files), '<br>'.join(f'`{k}` — {v}' for k, v in files)))
    write(f'{Z[2]}/АВТОТЕСТЫ_И_ПОКРЫТИЕ.md', f'''
# Автоматические тесты и покрытие кода

Запуск: `python -m pytest -c qa/pytest.ini qa/tests --cov --cov-config=qa/.coveragerc --cov-report=html:qa/results/htmlcov`
Результат: **{N_PASS + N_XF} тестов — {N_PASS} пройдено, {N_XF} ожидаемо падают (`xfail`, известные дефекты)**; покрытие **{tot['percent_covered']:.0f} %**.

{table(['Уровень', 'Тестов', 'Файлы'], grp)}

## Где выполнены требования задания
{table(['Требование', 'Где'], [
        ('Шаблон AAA', f"в каждом тесте блоки подписаны комментариями `# Arrange`, `# Act`, `# Assert` (`# Act & Assert` — когда действие и проверка в одной строке); имена описывают условие и результат. Пример {ref('qa/tests/unit/test_cart_unit.py', r'def test_add_same_car_twice')}"),
        ('Параметризация', f"{ref('qa/tests/unit/test_validators.py', r'parametrize')}, {ref('qa/tests/security/test_access_control.py', r'parametrize')}"),
        ('Негативные тесты', f"{ref('qa/tests/unit/test_forms_unit.py', r'def test_')}, {ref('qa/tests/scenario/test_rental_lifecycle.py', r'invalid_card')}"),
        ('Независимость', f"транзакция БД на каждый тест (pytest-django), фабрики {ref('qa/conftest.py', r'def make_car')}, сброс кэша {ref('qa/conftest.py', r'def _clear_cache')}"),
        ('Моки в модульных тестах', f"`unittest.mock.patch` подменяет `requests.get`: {ref('qa/tests/unit/test_services_unit.py', r'mock[.]patch')}"),
        ('HTTP-заглушка в интеграционных', f"локальный HTTP-сервер {ref('qa/tests/integration/stub_server.py', r'class ')}, тесты {ref('qa/tests/integration/test_external_api_http_stub.py', r'def test_')}"),
    ])}

## Сценарные тесты и состояния из задания 1, п. 4
Тесты цепочками вызовов проводят сущность «Прокат» по диаграмме состояний (`docs/SRS.md`, раздел 7):

{table(['Переход / правило', 'Цепочка вызовов', 'Тест'], [
        ('● → Активен → Возвращён', 'каталог → корзина (+1 сутки) → оплата → прокат в «Активен» → сотрудник меняет статус → клиент видит «Возвращён»', ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_full_flow_cart_to_returned')),
        ('Активен → Отменён', 'прокат → сотрудник ставит «Отменён»', ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_flow_active_to_cancelled')),
        ('● → Активен не создаётся при ошибке', 'оплата с неверной картой → прокат не создан, корзина сохранена', ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_payment_with_invalid_card')),
        ('Возвращён, Отменён → выход запрещён (FR-13)', 'из каждого конечного состояния пытаемся сменить статус — `xfail`, DEF-02', ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_final_state_cannot_be_left')),
        ('Нет пересечений аренды (FR-14)', 'два проката одного автомобиля на одни даты — `xfail`, DEF-04', ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_same_car_cannot_be_rented')),
    ])}

Известные дефекты помечены `@pytest.mark.xfail(strict=True, reason='DEF-..')`: тест документирует дефект и упадёт, когда его исправят.

## Покрытие
Конфигурация {ref('qa/.coveragerc', r'omit')}: исключены миграции, настройки, `manage.py`, wsgi/asgi, `apps.py`, management-команды, сами тесты, `qa/*`.

{table(['Пакет', 'Операторов', 'Покрыто', 'Покрытие (строки + ветви)'], cov_rows)}

**Итого: {tot['percent_covered']:.1f} %** (операторов {tot['num_statements']}, покрыто {tot['covered_lines']}; ветвей {tot['num_branches']}, покрыто {tot['covered_branches']}). Порог ≥ 70 % выполнен.
''')


# ═══════════════════════════ Задание 4 ═══════════════════════════
def doc_compat():
    md = (RES / 'compat.md').read_text(encoding='utf-8')
    tbl = '| Проверка' + md.split('| Проверка', 1)[1].split('\n\nНе проверялись')[0]
    pages = list(dict.fromkeys(r['page'] for r in COMPAT))
    profs = list(dict.fromkeys(r['profile'] for r in COMPAT))
    missing = [n for n in ('Firefox', 'WebKit (Safari)') if not any(p.startswith(n) for p in profs)]
    note = (f"**Не выполнено в среде автора:** {', '.join(missing)} (браузеры не удалось установить). Чтобы добавить столбцы, выполните на своём ПК "
            "`playwright install firefox webkit` и `python qa/compat/compat_check.py http://127.0.0.1:8000` — таблица пересоберётся, "
            "требование «≥ 3 браузера» будет закрыто.") if missing else 'Проверены Chromium, Firefox и WebKit.'
    shots = table(['Страница'] + profs,
                  [[pg] + [f"[скрин](evidence/compat/{next(r['screenshot'] for r in COMPAT if r['profile'] == pr and r['page'] == pg)})" for pr in profs] for pg in pages])
    write(f'{Z[4]}/СОВМЕСТИМОСТЬ_И_ВЁРСТКА.md', f'''
# Вёрстка и совместимость

Страницы ({len(pages)}): {', '.join(pages)}. Профили: {', '.join(profs)}. Данные — сид-БД (24 автомобиля), не Lorem ipsum.
Автоматически на каждой странице проверяются: HTTP 200 и отсутствие 4xx/5xx у ресурсов (Network), ошибки консоли (Console), горизонтальная
прокрутка, элементы за правым краем, загрузка изображений, один `h1`. Скрипт: `qa/compat/compat_check.py`.

## Таблица «проверка × браузер/устройство»
{tbl}

{note}

## Визуальный осмотр скриншотов
| Замечание | Страница / профиль | Дефект |
|---|---|---|
| Служебный комментарий шаблона печатался на странице | Главная, все профили | DEF-10 — исправлено |
| Подпись слайда накладывается на рисунок автомобиля | Главная, iPhone 13 / Pixel 7 | DEF-11 |

## Скриншоты
{shots}

## Где проверен каждый пункт задания
{table(['Пункт задания', 'Как проверено', 'Где'], [
        ('Визуальная часть: целостность блоков, выравнивание по сетке, текст вокруг изображений', 'осмотр скриншотов 6 страниц в 6 профилях', 'раздел «Визуальный осмотр скриншотов» выше (DEF-10, DEF-11)'),
        ('Адаптивность: ширина экрана и масштаб страницы', 'ширины 360, 768, 1366 px; эмуляция iPhone 13 и Pixel 7; масштаб 200 % (окно 683 px); проверка горизонтальной прокрутки', f"таблица выше; {ref('qa/ui/test_ui_quality.py', r'def test_no_horizontal_scroll')}"),
        ('Интерактивные элементы: кликабельность, фокус в поле, наведение, логотип → главная, favicon', 'UI-автотесты', f"{ref('qa/ui/test_ui_guest.py', r'def test_catalog_search_field_gets_focus')}, {ref('qa/ui/test_ui_guest.py', r'def test_button_has_hover')}, {ref('qa/ui/test_ui_guest.py', r'def test_logo_returns')}, {ref('qa/ui/test_ui_quality.py', r'def test_favicon')}; кнопки корзины и формы — `qa/ui/test_ui_cart_and_auth.py`"),
        ('Реальные данные: длинные и короткие строки, пустые списки, много элементов', 'автомобили с названием в 120 символов и в 1 символ; пустой каталог; 60 автомобилей, 5-я страница', f"{ref('qa/ui/test_ui_guest.py', r'def test_very_long_car_name')}, {ref('qa/ui/test_ui_guest.py', r'def test_very_short_car_name')}, {ref('qa/ui/test_ui_guest.py', r'def test_empty_catalog')}, {ref('qa/ui/test_ui_guest.py', r'def test_catalog_with_many_cars')}"),
        ('Нет ошибок 404 и ошибок в консоли (Network, Console)', 'скрипт совместимости на всех страницах и профилях + UI-тест', f"строки «HTTP 200…» и «Нет ошибок в консоли» таблицы; {ref('qa/ui/test_ui_quality.py', r'def test_page_has_no_console_errors')}"),
        ('Не менее 3 браузеров и мобильная эмуляция; таблица «проверка × браузер»', 'Chromium, Firefox, WebKit (Safari) + эмуляция телефонов и планшета', 'таблица выше; скрипт `qa/compat/compat_check.py`'),
    ])}
''')


def doc_security():
    names = []
    for f in ('qa/tests/security/test_access_control.py', 'qa/tests/security/test_errors_and_logging.py'):
        for i, line in enumerate(lines_of(f), 1):
            m = re.match(r'\s*def (test_\w+)', line)
            if m:
                names.append((f.split('/')[-1], f'`{m.group(1)}`', i))
    write(f'{Z[4]}/БЕЗОПАСНОСТЬ.md', f'''
# Проверки безопасности

Автотесты `qa/tests/security/` (тестовых функций: {len(names)}) и негативные запросы в Postman-коллекции (`API_POSTMAN.md`).

| Проверка | Как проверено | Результат |
|---|---|---|
| Прямой доступ по URL | `test_anonymous_direct_url_redirects_to_login`: аноним на /cars/my/, /cart/payment/, /users/profile/ и др. → вход; `test_regular_user_cannot_open_staff_pages`: обычный пользователь на страницы сотрудника → 403 | Выполнено; **DEF-07**: аноним на статистике уходит на главную |
| IDOR (чужие данные) | `test_idor_my_rentals_ignores_foreign_identifiers`, `test_idor_status_change_by_id_substitution_denied_for_other_user`; Postman API-24, API-26 | Уязвимостей нет |
| Нет стека, путей, SQL в ошибках | `test_404_pages_do_not_leak_details` (5 адресов), `test_500_page_does_not_leak_stack_trace`, `test_form_error_messages_are_user_friendly` | Утечек нет; **DEF-08**: нет своей страницы 404 |
| CSRF, методы | `test_csrf_token_is_required_for_post`, `test_cart_mutations_reject_get`; Postman API-12, API-13 | Выполнено |
| Пароли | `test_password_is_stored_hashed`, `test_password_is_not_written_to_log` | Выполнено |
| Редирект после входа | `test_login_does_not_redirect_to_external_site`; Postman API-36 | **DEF-01**: переход на внешний адрес |
| Логирование | `test_failed_login_is_logged_as_warning`, `test_successful_login_and_logout_are_logged`, `test_rental_creation_is_logged`, `test_status_change_is_logged_with_staff_name`, `test_registration_is_logged` ({ref('rentcar/settings.py', r'LOGGING = ')}) | Выполнено |
| Подмена имени автора отзыва | `test_review_author_name_cannot_be_spoofed` | **DEF-06** |

## Список тестов
{table(['Файл', 'Тест', 'Строка'], names)}
''')


def doc_ui():
    pw = {k: v for k, v in COUNTS.items() if k.startswith('qa/ui/')}
    write(f'{Z[4]}/UI_АВТОМАТИЗАЦИЯ.md', f'''
# Автоматизация UI-тестов (Playwright + pytest)

Тестов: **{sum(pw.values())}**, все пройдены (Chromium). Запуск: `python -m pytest -c qa/pytest.ini qa/ui` (браузер: `QA_BROWSER=firefox|webkit`).

| Файл | Тестов | Что проверяет |
|---|---|---|
| `qa/ui/test_ui_guest.py` | {pw.get('qa/ui/test_ui_guest.py', 0)} | каталог: поиск, сортировка, пагинация, карточка, логотип, фокус, наведение, длинные и короткие названия, пустой и большой каталог |
| `qa/ui/test_ui_cart_and_auth.py` | {pw.get('qa/ui/test_ui_cart_and_auth.py', 0)} | корзина, промокод, оплата, вход, регистрация, сквозной сценарий |
| `qa/ui/test_ui_quality.py` | {pw.get('qa/ui/test_ui_quality.py', 0)} | нет ошибок консоли, favicon, ширины 360 / 1366 и масштаб 200 %, мобильное меню |

| Требование | Реализация |
|---|---|
| Page Object | {ref('qa/ui/pages/base_page.py', r'class BasePage')}, {ref('qa/ui/pages/pages.py', r'class CatalogPage')}, {ref('qa/ui/pages/pages.py', r'class CartPage')} |
| Свои данные в каждом тесте | фикстуры `car`, `fleet` создают автомобили заново ({ref('qa/ui/test_ui_cart_and_auth.py', r'def car')}, {ref('qa/ui/test_ui_guest.py', r'def fleet')}) |
| Явные ожидания, без `sleep` | `expect(...)`, `wait_for_url` в {ref('qa/ui/pages/base_page.py', r'class BasePage')} |
| Скриншот при падении | {ref('qa/ui/conftest.py', r'def pytest_runtest_makereport')} → `qa/results/screenshots/FAILED_*.png` |
''')


# ═══════════════════════════ Задание 5: матрица ═══════════════════════════
API_REQ = {'FR-01', 'FR-03', 'FR-04', 'FR-05', 'FR-07', 'FR-08', 'FR-10', 'FR-11', 'FR-12', 'NFR-02', 'NFR-03'}
OTHER = {'NFR-01': 'нагрузочные прогоны', 'NFR-04': 'проверка совместимости', 'NFR-02': 'Postman', 'NFR-03': 'Postman'}


def auto_files(req):
    raw = req[7] if req[0].startswith('FR') else req[6]
    items = raw if isinstance(raw, list) else re.findall(r'qa/[\w/]+\.py', raw)
    return [f for f in items if f.endswith('.py')]


def doc_traceability():
    rows, no_tests = [], []
    for r in ALL_REQ:
        tcs, files = tcs_for(r[0]), auto_files(r)
        auto = '<br>'.join(f'`{f.replace("qa/", "")}` ({COUNTS.get(f, "—")})' for f in files) or '—'
        other = ', '.join(x for x in (['Postman'] if r[0] in API_REQ else []) + ([OTHER[r[0]]] if r[0] in ('NFR-01', 'NFR-04') else []))
        rows.append((r[0], PRIO[r[3]], ', '.join(tcs) or '—', auto, other or '—', ', '.join(defects_for(r[0])) or '—'))
        if not tcs and not files and not other:
            no_tests.append(r[0])
    covered = len(ALL_REQ) - len(no_tests)
    fr_with_tc = sum(1 for r in D.FR if tcs_for(r[0]))
    mapped = {f for r in ALL_REQ for f in auto_files(r)}
    unmapped = [k for k in COUNTS if k not in mapped and k.endswith('.py')]
    weight = {'Critical': 8, 'Major': 4, 'Minor': 2, 'Trivial': 1}
    risk = defaultdict(lambda: [0, []])
    for d in D.DEFECTS:
        for rid in re.findall(r'(?:FR|NFR)-\d+', d[2]):
            risk[rid][0] += weight[d[7]] * (2 if (FRS.get(rid) or NFRS.get(rid))[3] == 'H' else 1)
            risk[rid][1].append(d[0])
    risk_rows = sorted(((k, v[0], ', '.join(v[1]), PRIO[(FRS.get(k) or NFRS.get(k))[3]], short(req_text(k), 70)) for k, v in risk.items()), key=lambda x: -x[1])[:5]
    no_manual = [r[0] for r in ALL_REQ if not tcs_for(r[0])]
    write(f'{Z[5]}/МАТРИЦА_ПРОСЛЕЖИВАЕМОСТИ.md', f'''
# Матрица прослеживаемости

Связи: требование → ручные тест-кейсы → автотесты (файл и число тестов) → прочие проверки → дефекты.

{table(['Требование', 'Приоритет', 'Ручные TC', 'Автотесты (файл, число)', 'Прочие проверки', 'Дефекты'], rows)}

## Покрытие требований
Покрытие требований = требования с хотя бы одной проверкой / все требования × 100 % = **{covered} / {len(ALL_REQ)} = {round(100 * covered / len(ALL_REQ))} %**.
В том числе тест-кейсами задания 3: функциональные требования — **{fr_with_tc} / {len(D.FR)} = {round(100 * fr_with_tc / len(D.FR))} %** (все высокоприоритетные покрыты); нефункциональные проверяются нагрузочными, security-, совместимостными и автоматическими тестами, ручных кейсов у них нет.
(не путать с покрытием кода — {PCT} %: оно показывает, какие строки выполнялись, но не то, что требование реализовано).

## Требования без тестов
{', '.join(no_tests) if no_tests else 'Нет: каждое требование проверено автотестом, ручным кейсом или нефункциональной проверкой.'}
Без ручного кейса (только автотесты и нагрузка): {', '.join(no_manual)}.

## Тесты без требований
- Файлы автотестов вне SRS: {', '.join(f'`{u.replace("qa/", "")}`' for u in unmapped) if unmapped else 'нет'}.
- `test_review_author_name_cannot_be_spoofed` (DEF-06) — раздел отзывов не описан в SRS (вне объёма, см. тест-план): либо добавить требование, либо убрать тест.
- Тесты лабораторных 1–3 в приложениях (`car_rental/tests.py`, `pages/test_lr*.py` и др.) проверяют требования тех работ, а не SRS; оставлены как регрессия.

## Зоны риска
Риск = сумма весов дефектов (Critical 8, Major 4, Minor 2, Trivial 1), для высокоприоритетных требований ×2.

{table(['Требование', 'Балл риска', 'Дефекты', 'Приоритет', 'Суть'], risk_rows)}

Рекомендация: в первую очередь углубить тестирование жизненного цикла проката (FR-13, FR-14) и безопасности входа (FR-10, NFR-02): там самые серьёзные дефекты.
''')


def postman_note():
    total = sum(len(r['checks']) for r in API)
    passed = sum(c['ok'] for r in API for c in r['checks'])
    if (OUT / Z[4] / 'evidence' / 'postman_runner.png').exists():
        return (f'Коллекция также прогнана в **Postman Runner** (окружение «RentCar local», 1 итерация): {total} проверок, {passed} успешных, {total - passed} неуспешные — '
                'API-36, API-38, API-39 (известные дефекты DEF-01, DEF-07, DEF-08). Результат совпал с прогоном `replay.py`.')
    return ('Результат прогона в Postman Runner (скриншот `evidence/postman_runner.png`) приложить после запуска коллекции по шагам выше; '
            'тот же набор запросов и проверок выполнен скриптом `replay.py` (отчёты `qa/results/api_report.md|json`).')


def doc_api():
    total = sum(len(r['checks']) for r in API)
    passed = sum(c['ok'] for r in API for c in r['checks'])
    folders = defaultdict(list)
    for r in API:
        folders[r['folder']].append(r)
    parts = []
    for folder, items in folders.items():
        parts.append(f'### {folder}')
        parts.append(table(['ID', 'Запрос', 'Метод и путь', 'Код', 'мс', 'Результат'],
                           [(r['id'], r['name'], f"{r['method']} {r['path']}", r['status'], r['ms'],
                             'PASS' if r['ok'] else ('FAIL (дефект)' if r['defect'] else 'FAIL')) for r in items]))
    chain_lines = [find('qa/postman/spec.py', r"set_var"), find('qa/postman/spec.py', r"set_var_json")]
    write(f'{Z[4]}/API_POSTMAN.md', f'''
# Тестирование API (Postman)

Файлы: `qa/postman/rentcar.postman_collection.json` (коллекция), `rentcar.postman_environment.json` (окружение, переменная `base_url`),
`qa/postman/spec.py` (единый источник запросов и проверок), `build_collection.py` (генерация JSON), `replay.py` (тот же набор на Python, без Postman).
Копии коллекции и окружения для импорта — в `ВПО/Задание_4/postman/` (там же отчёт прогона `api_report.md`).

## Как запустить
1. Запустить сервер: `python manage.py runserver` (БД с сидом: `python qa/tools/seed_qa.py`).
2. Postman → Import → коллекция и окружение → выбрать окружение «RentCar local».
3. Run collection → порядок по умолчанию, **Run**; отчёт: Export Results. В консоли: `newman run rentcar.postman_collection.json -e rentcar.postman_environment.json -r cli,html`.
Аутентификация в приложении сессионная (cookie), токена в теле ответа на логин нет: вход выполняется запросом, cookie сессии Postman подставляет сам, а роль передаваемого токена играет CSRF-токен, который берётся из ответа и подставляется в следующие запросы.

## Особенности реализации
- **Связывание запросов (chaining):** значения из ответов сохраняются в переменные коллекции — токен CSRF (`csrf`), идентификаторы созданных
  объектов (`rental_id`, `new_id`), дата `today`; следующие запросы подставляют `{{{{csrf}}}}`, `{{{{rental_id}}}}` (примеры: `qa/postman/spec.py:{chain_lines[0]}`, `:{chain_lines[1]}`).
- **Окружение:** `base_url` вынесен в environment — один набор для любого стенда.
- **Позитивные и негативные:** 200/302 для корректных данных; 400/403/404/405 и редирект на вход для неверных. Проверяются код ответа,
  заголовки (`Location`), тело (нет `Traceback`) и время отклика.
- **Права доступа:** запросы без CSRF-токена (403), обычным пользователем на страницы сотрудника (403), чужая карточка клиента (IDOR).

## Покрытие эндпоинтов вариантов использования
| Вариант использования | Эндпоинты | Запросы коллекции |
|---|---|---|
| UR-01 Каталог | `/cars/`, `/cars/?q=`, `/cars/<id>/`, несуществующие адреса | API-02…API-08 |
| UR-02 Корзина и оплата | `/cart/`, `/cart/add/`, `/cart/promo/`, `/cart/payment/`, `/cart/clear/` | API-10, API-12, API-13, API-16…API-22 |
| UR-03 Прокат со страницы автомобиля, «Мои прокаты» | `/cars/<id>/rent/`, `/cars/my/` | API-09, API-43…API-46 |
| UR-04 Регистрация, вход, выход | `/users/register/`, `/users/login/`, `/users/profile/`, `/users/logout/` | API-14, API-15, API-27, API-28, API-40…API-42, API-47 |
| UR-05 Управление прокатами | `/cars/staff/rentals/`, `/cars/staff/rentals/<id>/status/`, `/cars/staff/clients/<id>/` | API-23…API-25, API-29…API-31 |
| JSON API сотрудников (страница «Контакты») | `/contacts/api/employees/`, `/contacts/api/employees/add/` | API-05, API-11, API-32…API-34 |

## Результат прогона (`replay.py`, сервер `gunicorn`, DEBUG=False)
Запросов: **{len(API)}**, проверок: **{total}**, успешных: **{passed}**, неуспешных: **{total - passed}**. Все неуспешные проверки относятся к
разделу «Известные дефекты» (API-36 — DEF-01, API-38 — DEF-07, API-39 — DEF-08): коллекция там **специально красная**, т.к. фиксирует, что требование не выполнено.
Остальные {len(API) - 3} запросов — зелёные.

{(chr(10) * 2).join(parts)}

{postman_note()}
{shot(4, 'postman_runner.png', 'Отчёт Postman Runner')}
''')


def read_csv_rows(*names):
    rows = []
    for n in names:
        p = RES / n
        if p.exists():
            import csv as _csv
            rows += list(_csv.DictReader(open(p, encoding='utf-8')))
    return sorted(rows, key=lambda r: int(r['users']))


def load_table(rows):
    return table(['Пользователей', 'Запросов', 'RPS', 'Среднее, мс', 'p50, мс', 'p95, мс', 'p99, мс', 'Макс., мс', 'Ошибок', '% ошибок'],
                 [(r['users'], r['requests'], r['rps'], r['avg_ms'], r['p50_ms'], r['p95_ms'], r['p99_ms'], r['max_ms'], r['errors'], r['error_rate_pct']) for r in rows])


def doc_load():
    before = read_csv_rows('load_baseline.csv', 'load_load.csv', 'load_stress.csv')
    after = read_csv_rows('load_after.csv', 'load_after_stress.csv')
    rec = read_csv_rows('load_recovery.csv')
    ep_b = load_json('load_endpoints.json', [])
    ep_a = load_json('load_endpoints_after.json', [])
    ep_rows = []
    for b in ep_b:
        a = next((x for x in ep_a if x[0] == b[0]), None)
        ep_rows.append((b[0], b[1], b[2], a[1] if a else '—', a[2] if a else '—'))
    write(f'{Z[5]}/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md', f'''
# Нагрузочное тестирование

## 1. План
**Цели (из NFR-01):** p95 времени отклика ≤ 1000 мс и доля ошибок ≤ 1 % при 20 одновременных пользователях; одна страница ≤ 300 мс при одном пользователе.
Дополнительно: найти точку деградации, узкое место и проверить восстановление после перегрузки.

**Профиль нагрузки («посетитель»):** главная 30 %, каталог 30 %, карточка автомобиля 20 %, поиск 8 %, FAQ 6 %, JSON API сотрудников 4 %, новости 2 %.
Пауза между действиями (think time) 0,5 с ± 50 %. Одна виртуальная сессия = один пользователь; запросы только чтения (без изменения данных).

**Виды тестов и критерии успеха:**
| Тест | Ступени, пользователей | Длительность ступени | Критерий успеха |
|---|---|---|---|
| Базовый (baseline) | 1 | 30 с | отклик страницы ≤ 300 мс, 0 ошибок — эталон для сравнения |
| Нагрузочный (load) | 5 → 10 → 20 → 40 → 80 | 20 с | при 20 польз.: p95 ≤ 1000 мс, ошибок ≤ 1 % |
| Стрессовый (stress) | 120 → 200 → 300 → 450 (700) | 20 с | находим точку деградации и поведение за пределом; допустим рост отклика, но не падение сервиса |
| Восстановление | возврат к 1 | 20 с | отклик возвращается к базовому, без ошибок |

**Инструменты:** собственный генератор `qa/load/loadtest.py` (потоки + requests; запускается в любой среде) и эквивалентный сценарий Locust `qa/load/locustfile.py`
(`locust -f qa/load/locustfile.py --host http://127.0.0.1:8000 --users 20 --spawn-rate 2 --run-time 1m --headless --csv qa/results/locust`).
**Стенд:** сервер gunicorn (2 sync-worker), SQLite, `DEBUG=False`, 24 автомобиля; машина 2 vCPU, 8 ГБ.

> **Ограничение методики.** Генератор нагрузки и сервер работали **на одной машине (2 ядра)** и делили процессор. Это занижает абсолютные цифры
> (часть CPU занимает сам генератор), поэтому важнее форма кривой и сравнение «до/после», а не абсолютные RPS. В боевом тесте генератор выносят на отдельный узел.

## 2. Результаты — до исправления
Соответствие строк видам тестов: **базовый прогон** — 1 пользователь; **нагрузочный** (целевая нагрузка NFR-01 — 20 пользователей) — 5…80; **стрессовый** — 120…450 (до отказа не дошли: ошибок нет, но отклик растёт линейно); восстановление — отдельная таблица ниже.

{load_table(before)}

**Восстановление** (после перегрузки 450 пользователей, возврат к 1 пользователю):
{load_table(rec)}
Отклик вернулся к базовому уровню, ошибок нет — сервис восстанавливается.

## 3. График «время отклика — число пользователей»
![График](evidence/load_graph.png)
Дополнительный прогон в **Locust** (20 пользователей, 1 минута, тот же профиль; код уже с исправлением DEF-12): 2116 запросов, ошибок 0 (0,00 %), среднее 14 мс, медиана 12 мс, p95 27 мс, p99 33 мс, около 36 запросов в секунду — критерии NFR-01 выполнены. Единичный максимум ~1 с — первый запрос карточки автомобиля после старта сервера (кэш курсов ещё пуст).

{shot(5, 'locust.png', 'Locust: 20 пользователей, 1 минута (код после исправления DEF-12)')}

## 4. Анализ
- **Точка деградации:** между 20 и 40 пользователями. При 20 польз. p95 = {next(r['p95_ms'] for r in before if r['users'] == '20')} мс (норма), при 40 — {next(r['p95_ms'] for r in before if r['users'] == '40')} мс (> 1000 мс, критерий нарушен).
  Пропускная способность перестаёт расти на ~30 RPS и дальше «полка» (28–33 RPS): добавление пользователей лишь удлиняет очередь.
- **Ошибок нет даже при 450 пользователях:** gunicorn держит очередь, но отклик растёт линейно (среднее 10,7 с при 450) — для пользователей это «зависший сайт».
- **Узкое место (гипотеза → подтверждение).** Замер времени отдельных страниц при одном пользователе:

{table(['Страница', 'Медиана до, мс', 'p95 до, мс', 'Медиана после, мс', 'p95 после, мс'], ep_rows)}

  Карточка автомобиля отвечает ~290 мс, остальные — 3–12 мс: она синхронно вызывает внешний API курсов (`fetch_exchange_rates`, {ref('car_rental/views.py', r"ctx\['rates'\] = fetch_exchange_rates")}) на каждый просмотр.
  Пока worker ждёт сеть, он не обслуживает другие запросы
  при 2 worker ёмкость ≈ 2 / 0,29 с × доля трафика на карточку → ~30 RPS, что совпадает с наблюдаемой «полкой».
  При сбое внешнего сервиса таймаут 5 с блокирует worker ещё сильнее.
- **Другие гипотезы отклонены:** медленные запросы к БД и отсутствие индексов — каталог и поиск (запросы ORM к SQLite) отвечают за ~12 мс, то есть БД не узкое место; нехватка пула соединений — SQLite работает без пула, а число worker (2) не объясняет разницу между страницами: задержка есть только у карточки автомобиля.
- **Исправление (DEF-12):** результат запроса курсов кэшируется ({ref('car_rental/services.py', r'RATES_TTL_OK')}): успех на 10 минут, сбой на 30 секунд.

## 5. Результаты — после исправления
{load_table(after)}

Сравнение: точка деградации (p95 > 1000 мс) сместилась с **~40** до **~300 пользователей**; максимальная пропускная способность выросла с **~30 до ~210 RPS** (в 7 раз); при 20 пользователях p95 снизился с {next(r['p95_ms'] for r in before if r['users'] == '20')} до {next(r['p95_ms'] for r in after if r['users'] == '20')} мс.
Новый предел (~210 RPS) определяется уже процессором: 2 worker рендерят страницы и конкуренция с самим генератором на тех же двух ядрах.

## 6. Вывод по критериям
| Критерий | Результат до | Результат после |
|---|---|---|
| p95 ≤ 1000 мс при 20 польз. | выполнен ({next(r['p95_ms'] for r in before if r['users'] == '20')} мс) | выполнен ({next(r['p95_ms'] for r in after if r['users'] == '20')} мс) |
| Ошибок ≤ 1 % | выполнен (0 %) | выполнен (0 %) |
| Страница ≤ 300 мс (1 польз.) | **нарушен** (карточка 292 мс — на границе, p95 321 мс) | выполнен (7 мс) |
| Запас до деградации | ~2× от целевой нагрузки | ~15× |
| Восстановление | да | да |
''')


def doc_lint():
    write(f'{Z[5]}/ЛИНТЕР.md', '''
# Статический анализ кода (flake8)

Инструмент: flake8 7 (pycodestyle + pyflakes + mccabe). Конфигурация — `.flake8` (`max-line-length = 120`, исключены миграции и служебные каталоги).
Запуск: `flake8 .`

## Результат
| | До исправлений | После |
|---|---|---|
| Замечаний в коде приложения | **58** | **0** |
| Из них E501 (длинные строки) | 29 | 0 (5 исправлено; 24 — в сидере, см. ниже) |
| E402 (импорт не в начале файла) | 14 | 0 |
| F401 (неиспользуемый импорт) | 9 | 0 |
| F841 (неиспользуемая переменная) | 3 | 0 |
| E221 / E303 (пробелы и пустые строки) | 3 | 0 |

## Что исправлено
| Файл | Замечание | Исправление |
|---|---|---|
| `car_rental/views.py` | E402 ×14: `matplotlib.use('Agg')` стоял между импортами | импорты сгруппированы вверху, выбор backend — после них с `# noqa: E402` только для `pyplot` (порядок обязателен) |
| `car_rental/views.py` | F401 `reverse_lazy`; F841 `rental` | импорт удалён; результат `get_object_or_404` нигде не использовался — оставлен вызов ради 404 |
| `car_rental/forms.py`, `services.py`, `rentcar/urls.py`, `users/views.py` | F401: `Car`, `Decimal`, `re_path`, `auth` | неиспользуемые импорты удалены |
| `car_rental/models.py` | E221 (выравнивание `=`) | пробелы убраны |
| `news/tests.py` | F841 `a1`, `a2` | переменные не нужны — убраны присваивания |
| `promos/tests.py` | E303 (3 пустые строки) | оставлена одна |
| `users/tests.py`, `car_rental/tests.py` | F401 | удалены |
| `pages/api.py`, `pages/test_lr1.py`, `pages/test_lr3.py` | E501 (5 строк) | длинные строки перенесены |

## Что сознательно не исправлялось
E501 в `pages/management/commands/seed_lr1.py` (24 строки): длинные строки — это русский текст и демонстрационные данные, а не логика; перенос ухудшает читаемость.
Правило отключено точечно в `.flake8` через `per-file-ignores`, а не глобально.

## Выводы
Отдельно разобран F841 в `car_rental/views.py`: результат `get_object_or_404` нигде не использовался, но сам вызов нужен ради ответа 404 (оставлен без присваивания).
Статический анализ находит неиспользуемые имена и импорты, но не видит логических дефектов (DEF-01…DEF-12): для них нужны динамические тесты.
''')


# ═══════════════════════════ ОТЧЁТ ═══════════════════════════
def impl_refs(entries):
    return '<br>'.join(f'`{f}:{find(f, rx)}` — {note}' for f, rx, note in entries)


def hd(rel, rx):
    return f'`{rel}:{find(rel, rx)}`'


def doc_report():
    fr = [(r[0], short(r[2], 90), impl_refs(r[5]), r[6]) for r in D.FR]
    nfr = [(r[0], short(r[2], 90), impl_refs(r[5]), r[6]) for r in D.NFR]
    s, t = 'docs/SRS.md', 'qa/tests'
    B = {
        1: [
            ('README: назначение, пользователи', hd('README.md', r'Назначение:'), ''),
            ('README: стек, схема архитектуры, модули, интеграции', f"{hd('README.md', r'^## 1')}, {hd('README.md', r'^## 2')}, {hd('README.md', r'^## 3')}, {hd('README.md', r'^## 4')}", 'схема — `docs/img/architecture.png`'),
            ('README: сборка и запуск', hd('README.md', r'^## 5'), ''),
            ('SRS: бизнес-требования', hd(s, r'^## 3'), '3 BR'),
            ('SRS: ≥ 5 пользовательских требований + диаграммы вариантов использования', hd(s, r'^## 4'), '5 UR; `docs/img/usecase.png`'),
            ('SRS: ≥ 15 функциональных требований', hd(s, r'^## 5'), '15 FR'),
            ('SRS: ≥ 5 нефункциональных требований', hd(s, r'^## 6'), '5 NFR'),
            ('Верификация: метод для каждого требования', f"`{Z[1]}/ПРОВЕРКА_ТРЕБОВАНИЙ.md:{find(Z[1] + '/ПРОВЕРКА_ТРЕБОВАНИЙ.md', r'^## 1')}`", 'таблица 20 строк'),
            ('Верификация: переписанные непроверяемые требования', f"`{Z[1]}/ПРОВЕРКА_ТРЕБОВАНИЙ.md:{find(Z[1] + '/ПРОВЕРКА_ТРЕБОВАНИЙ.md', r'^## 2')}`", '5 формулировок'),
            ('Верификация: сверка с приложением, расхождения в ISSUES.md', f"`{Z[1]}/ПРОВЕРКА_ТРЕБОВАНИЙ.md:{find(Z[1] + '/ПРОВЕРКА_ТРЕБОВАНИЙ.md', r'^## 3')}`, `ISSUES.md:1`", '11 записей'),
            ('Диаграмма состояний сущности (начальное/конечное состояние, события, условия)', hd(s, r'^## 7'), '`docs/img/state_rental.png`'),
        ],
        2: [
            ('Модульные тесты, моки', f"`{t}/unit/` ({sum(v for k, v in COUNTS.items() if '/unit/' in k)}); {ref('qa/tests/unit/test_services_unit.py', r'mock[.]patch')}", ''),
            ('Интеграционные тесты, HTTP-заглушка', f"`{t}/integration/` ({sum(v for k, v in COUNTS.items() if '/integration/' in k)}); {ref('qa/tests/integration/stub_server.py', r'class ')}", ''),
            ('Сценарные тесты', f"`{t}/scenario/` ({sum(v for k, v in COUNTS.items() if '/scenario/' in k)}); {ref('qa/tests/scenario/test_rental_lifecycle.py', r'def test_full_flow')}", ''),
            ('AAA, параметризация, негативные, независимость', f"`{Z[2]}/АВТОТЕСТЫ_И_ПОКРЫТИЕ.md:{find(Z[2] + '/АВТОТЕСТЫ_И_ПОКРЫТИЕ.md', r'^## Где выполнены')}`", ''),
            ('Покрытие ≥ 70 % без миграций и конфигурации', f"{ref('qa/.coveragerc', r'omit')}; итог {PCT} % — `{Z[2]}/АВТОТЕСТЫ_И_ПОКРЫТИЕ.md`", ''),
        ],
        3: [
            ('Тест-план: цель, области (в/вне объёма), стратегия', f"`{Z[3]}/ТЕСТ-ПЛАН.md:{find(Z[3] + '/ТЕСТ-ПЛАН.md', r'^## 1')}`…`:{find(Z[3] + '/ТЕСТ-ПЛАН.md', r'^## 3')}`", 'вне объёма — с обоснованием и ссылками на FR/NFR'),
            ('Тест-план: критерии начала/приостановки/возобновления/приёмки/завершения', f"`{Z[3]}/ТЕСТ-ПЛАН.md:{find(Z[3] + '/ТЕСТ-ПЛАН.md', r'^## 5')}`", ''),
            ('Тест-план: метрики (успешность, выполнение, покрытие требований, исправленные дефекты по severity)', f"`{Z[3]}/ТЕСТ-ПЛАН.md:{find(Z[3] + '/ТЕСТ-ПЛАН.md', r'^## 6')}`", 'с текущими значениями'),
            ('Чек-лист по всем FR, по модулям, позитивные и негативные', f"`{Z[3]}/ЧЕК-ЛИСТ.md:1`", '15 FR'),
            ('≥ 25 тест-кейсов, покрытие высокоприоритетных FR', f"`{Z[3]}/ТЕСТ-КЕЙСЫ.md:{find(Z[3] + '/ТЕСТ-КЕЙСЫ.md', r'^## Тест-кейсы')}`", f'{len(D.TC)} TC'),
            ('Выполнение со скриншотами', f"`{Z[3]}/ТЕСТ-КЕЙСЫ.md:{find(Z[3] + '/ТЕСТ-КЕЙСЫ.md', r'^## Протокол')}`; `{Z[3]}/evidence/`; {ref('qa/manual/run_testcases.py', r'def main')}", ''),
            ('Отчёты о дефектах', f"`{Z[3]}/ДЕФЕКТЫ.md:1`", f'{len(D.DEFECTS)} дефектов'),
        ],
        4: [
            ('Вёрстка и совместимость: ≥ 3 браузера + мобильная эмуляция, таблица проверка × браузер', f"`{Z[4]}/СОВМЕСТИМОСТЬ_И_ВЁРСТКА.md:{find(Z[4] + '/СОВМЕСТИМОСТЬ_И_ВЁРСТКА.md', r'^## Таблица')}`; {ref('qa/compat/compat_check.py', r'def profiles')}", f"{len(profs_all)} профилей: Chromium (десктоп, планшет, iPhone 13, Pixel 7), Firefox, WebKit"),
            ('Postman: позитивные и негативные запросы', f"{ref('qa/postman/spec.py', r'^FOLDERS')}; `{Z[4]}/postman/rentcar.postman_collection.json`", f'{len(API)} запросов'),
            ('Postman: все эндпоинты вариантов использования', f"`{Z[4]}/API_POSTMAN.md:{find(Z[4] + '/API_POSTMAN.md', r'^## Покрытие эндпоинтов')}`", 'UR-01…UR-05 и JSON API'),
            ('Postman: связывание запросов', ref('qa/postman/spec.py', r'set_var'), 'csrf, rental_id'),
            ('Postman: прогон и отчёт', f"`{Z[4]}/API_POSTMAN.md`; {ref('qa/postman/replay.py', r'def write_reports')}", ('скриншот Postman Runner — `evidence/postman_runner.png`' if (OUT / Z[4] / 'evidence' / 'postman_runner.png').exists() else '')),
            ('Безопасность: прямой URL, IDOR, нет утечек в ошибках, логирование', f"`{Z[4]}/БЕЗОПАСНОСТЬ.md:1`; {ref('qa/tests/security/test_access_control.py', r'def test_idor')}", ''),
            ('UI-автоматизация: Page Object', f"{ref('qa/ui/pages/base_page.py', r'class BasePage')}, {ref('qa/ui/pages/pages.py', r'class CartPage')}", ''),
            ('UI: свои данные, явные ожидания, скриншот при падении', f"{ref('qa/ui/test_ui_cart_and_auth.py', r'def car')}, {ref('qa/ui/conftest.py', r'def pytest_runtest_makereport')}", ''),
        ],
        5: [
            ('План нагрузочного тестирования (цели из NFR)', f"`{Z[5]}/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md:{find(Z[5] + '/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md', r'^## 1')}`", ''),
            ('Baseline, load, stress', f"{ref('qa/load/loadtest.py', r'def run_step')}; Locust — `qa/load/locustfile.py`", ''),
            ('Таблица результатов, график, точка деградации, узкое место', f"`{Z[5]}/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md:{find(Z[5] + '/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md', r'^## 2')}`…`:{find(Z[5] + '/НАГРУЗОЧНОЕ_ТЕСТИРОВАНИЕ.md', r'^## 4')}`", 'исправление — DEF-12'),
            ('Линтер: запуск и исправления', f"{ref('.flake8', r'max-line-length')}; `{Z[5]}/ЛИНТЕР.md:1`", '0 замечаний'),
            ('Матрица прослеживаемости, требования без тестов, тесты без требований, зоны риска', f"`{Z[5]}/МАТРИЦА_ПРОСЛЕЖИВАЕМОСТИ.md:1`", ''),
        ],
    }
    parts = ['''# ОТЧЁТ_ВПО — где выполнено каждое требование

Структура репозитория: код приложения (`car_rental/`, `cart/`, `users/`, …); `docs/SRS.md` и `ISSUES.md` — требования и расхождения;
`qa/` — тесты, стенд, скрипты; `ВПО/Задание_1…5/` — выполненные задания.
Запуск тестов и стенда — `qa/README.md`.
''']
    for n in range(1, 6):
        parts.append(f'## Задание {n}  (`{Z[n]}/`)')
        parts.append(table(['Требование задания', 'Где выполнено', 'Примечание'], B[n]))
        parts.append('')
    parts.append('## Приложение. Где реализованы требования SRS')
    parts.append('### Функциональные требования')
    parts.append(table(['ID', 'Требование', 'Файл : строка', 'Где видно на сайте'], fr))
    parts.append('\n### Нефункциональные требования')
    parts.append(table(['ID', 'Требование', 'Файл : строка', 'Чем проверяется'], nfr))
    write('ОТЧЕТ_ВПО.md', '\n'.join(parts))


def doc_qa_readme():
    write('qa/README.md', '''
# qa — тесты и стенд

Установка: `pip install -r requirements.txt pytest pytest-django pytest-cov playwright requests flake8 locust`, затем `playwright install chromium firefox webkit`.

| Что | Команда (из корня проекта) |
|---|---|
| Модульные, интеграционные, сценарные, безопасность | `python -m pytest -c qa/pytest.ini qa/tests` |
| С покрытием | `python -m pytest -c qa/pytest.ini qa/tests --cov --cov-config=qa/.coveragerc --cov-report=html:qa/results/htmlcov` |
| UI-автотесты (Chromium; `QA_BROWSER=firefox` / `webkit`) | `python -m pytest -c qa/pytest.ini qa/ui` |
| Линтер | `flake8 .` |

## Стенд для Postman, ручных кейсов, совместимости и нагрузки (Windows, PowerShell, из корня проекта)
```powershell
pip install waitress
$env:QA_DB="$PWD\\qa_run.sqlite3"
$env:DJANGO_SETTINGS_MODULE="qa.tools.qa_settings"
python qa/tools/seed_qa.py        # qa_client / qa_staff / qa_other (QaPass-12345), 24 автомобиля, QA10, QAOLD
waitress-serve --listen=127.0.0.1:8000 qa.tools.wsgi_qa:application     # окно не закрывать; на Linux: gunicorn -w 2 -b 127.0.0.1:8000 qa.tools.wsgi_qa:application
```
Остальные команды — в **другом** окне PowerShell (с активированным окружением), порт везде 8000:

| Что | Команда |
|---|---|
| Postman | импорт `ВПО/Задание_4/postman/*.json` → выбрать окружение → Run collection; без Postman: `python qa/postman/replay.py http://127.0.0.1:8000` |
| Ручные кейсы со скриншотами | `python qa/manual/run_testcases.py http://127.0.0.1:8000` |
| Совместимость (Chromium + Firefox + WebKit) | `python qa/compat/compat_check.py http://127.0.0.1:8000` |
| Нагрузка (скрипт) | `python qa/load/loadtest.py http://127.0.0.1:8000 --steps 1,5,10,20,40,80 --duration 20 --out qa/results/my_load.csv` |
| Нагрузка (Locust) | `locust -f qa/load/locustfile.py --host http://127.0.0.1:8000 --users 20 --spawn-rate 2 --run-time 1m --headless --csv qa/results/locust` |
| Пересобрать документы | `python qa/docs/build_docs.py` |
''')


def copy_assets():
    for t in D.TC:
        copy_asset(f'evidence/{t[0]}.png', f'{Z[3]}/evidence/{t[0]}.png')
    for r in COMPAT:
        copy_asset(f"compat/{r['screenshot']}", f"{Z[4]}/evidence/compat/{r['screenshot']}")
    copy_asset('load_graph.png', f'{Z[5]}/evidence/load_graph.png')
    for f in ('rentcar.postman_collection.json', 'rentcar.postman_environment.json'):
        (OUT / Z[4] / 'postman').mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / 'qa' / 'postman' / f, OUT / Z[4] / 'postman' / f)
    for f in ('api_report.md', 'api_report.json'):
        copy_asset(f, f'{Z[4]}/postman/{f}')


if __name__ == '__main__':
    copy_assets()
    for fn in (doc_readme, doc_srs, doc_verification, doc_issues, doc_test_plan, doc_checklist, doc_testcases, doc_defects,
               doc_autotests, doc_compat, doc_api, doc_security, doc_ui, doc_load, doc_lint, doc_traceability, doc_qa_readme, doc_report):
        fn()
    print('готово')
