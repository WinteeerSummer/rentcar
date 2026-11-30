# Автоматизация UI-тестов (Playwright + pytest)

Тестов: **36**, все пройдены (Chromium). Запуск: `python -m pytest -c qa/pytest.ini qa/ui` (браузер: `QA_BROWSER=firefox|webkit`).

| Файл | Тестов | Что проверяет |
|---|---|---|
| [`qa/ui/test_ui_guest.py`](../../qa/ui/test_ui_guest.py) | 11 | каталог: поиск, сортировка, пагинация, карточка, логотип, фокус, наведение, длинные и короткие названия, пустой и большой каталог |
| [`qa/ui/test_ui_cart_and_auth.py`](../../qa/ui/test_ui_cart_and_auth.py) | 9 | корзина, промокод, оплата, вход, регистрация, сквозной сценарий |
| [`qa/ui/test_ui_quality.py`](../../qa/ui/test_ui_quality.py) | 16 | нет ошибок консоли, favicon, ширины 360 / 1366 и масштаб 200 %, мобильное меню |

| Требование | Реализация |
|---|---|
| Page Object | [`qa/ui/pages/base_page.py:5`](../../qa/ui/pages/base_page.py#L5), [`qa/ui/pages/pages.py:19`](../../qa/ui/pages/pages.py#L19), [`qa/ui/pages/pages.py:62`](../../qa/ui/pages/pages.py#L62) |
| Свои данные в каждом тесте | фикстуры `car`, `fleet` создают автомобили заново ([`qa/ui/test_ui_cart_and_auth.py:22`](../../qa/ui/test_ui_cart_and_auth.py#L22), [`qa/ui/test_ui_guest.py:14`](../../qa/ui/test_ui_guest.py#L14)) |
| Явные ожидания, без `sleep` | `expect(...)`, `wait_for_url` в [`qa/ui/pages/base_page.py:5`](../../qa/ui/pages/base_page.py#L5) |
| Скриншот при падении | [`qa/ui/conftest.py:32`](../../qa/ui/conftest.py#L32) → `qa/results/screenshots/FAILED_*.png` |
