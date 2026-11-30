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
$env:QA_DB="$PWD\qa_run.sqlite3"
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
