import logging
import os

from django.contrib import messages
from django.contrib.staticfiles import finders
from django.core.files.storage import default_storage
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils.text import get_valid_filename

from car_rental.models import BodyType, Car
from partners.models import Partner

from .models import CompanyInfo, Employee, SliderSetting

logger = logging.getLogger(__name__)

# Параметры загрузки файла на странице-справочнике (input type="file")
UPLOAD_ALLOWED_EXTENSIONS = {'.txt', '.pdf', '.png', '.jpg', '.jpeg'}
UPLOAD_MAX_SIZE = 2 * 1024 * 1024  # 2 МБ


def home(request):
    """
    Главная страница: баннер, каталог автомобилей, последняя статья,
    компании-партнёры (с логотипами и ссылками на сайты).
    """
    latest_article = None
    try:
        from news.models import Article
        latest_article = (
            Article.objects.filter(is_published=True)
            .order_by('-published_at')
            .first()
        )
    except Exception:
        # Если приложение news ещё не смигрировано — не ломаем главную
        logger.warning('Не удалось получить последнюю статью из news')

    cars = Car.objects.select_related('car_model__body_type', 'car_park').order_by(
        '-year', 'car_model__brand', 'car_model__model_name'
    )[:6]
    body_types = BodyType.objects.annotate(cars_count=Count('car_models__cars')).filter(cars_count__gt=0)
    partners = Partner.objects.filter(is_active=True)

    logger.debug('home: last article = %s, partners = %s', latest_article, len(partners))
    return render(request, 'pages/home.html', {
        'latest_article': latest_article,
        'cars': cars,
        'body_types': body_types,
        'partners': partners,
        'slider_delay': SliderSetting.load().delay,     # ЛР3: время показа слайда задаёт администратор
    })


def about(request):
    """Страница «О компании»."""
    company = CompanyInfo.objects.prefetch_related('history').first()
    logger.debug('about: company = %s', company)
    return render(request, 'pages/about.html', {'company': company})


def contacts(request):
    """Страница «Контакты» — список сотрудников."""
    employees = Employee.objects.all()
    logger.debug('contacts: employees count = %s', employees.count())
    return render(request, 'pages/contacts.html', {'employees': employees})


def contacts_table(request):
    """ЛР3: таблица сотрудников (сортировка, пагинация, фильтр, чекбоксы). Данные грузит JS с сервера."""
    return render(request, 'pages/contacts_table.html', {
        'can_add': request.user.is_authenticated and request.user.is_staff,
    })


# Chart.js: если файл скачан в static/js/vendor/ — берём его, иначе подключаем с CDN
CHART_LOCAL_PATH = 'js/vendor/chart.umd.min.js'
CHART_CDN_URL = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js'


def js_lab(request):
    """ЛР3: страница заданий по JS, не связанных с интерактивностью сайта (задания 4, 8, 9, 10, 11)."""
    return render(request, 'pages/js_lab.html', {
        'chart_local': bool(finders.find(CHART_LOCAL_PATH)),
        'chart_cdn_url': CHART_CDN_URL,
    })


def privacy(request):
    """Страница «Политика конфиденциальности»."""
    return render(request, 'pages/privacy.html')


def _handle_upload(request):
    """Сохраняет загруженный файл (только для авторизованных). Возвращает redirect."""
    if not request.user.is_authenticated:
        messages.error(request, 'Загружать файлы могут только авторизованные пользователи.')
        return redirect('users:login')

    uploaded = request.FILES.get('document')
    if uploaded is None:
        messages.error(request, 'Выберите файл для загрузки.')
        return redirect(request.path + '#upload')

    extension = os.path.splitext(uploaded.name)[1].lower()
    if extension not in UPLOAD_ALLOWED_EXTENSIONS:
        messages.error(request, 'Допустимые типы файлов: ' + ', '.join(sorted(UPLOAD_ALLOWED_EXTENSIONS)) + '.')
        return redirect(request.path + '#upload')
    if uploaded.size > UPLOAD_MAX_SIZE:
        messages.error(request, 'Файл слишком большой (максимум 2 МБ).')
        return redirect(request.path + '#upload')

    safe_name = get_valid_filename(os.path.basename(uploaded.name))
    saved_name = default_storage.save(f'uploads/{request.user.pk}/{safe_name}', uploaded)
    logger.info('Файл загружен пользователем %s: %s', request.user, saved_name)
    messages.success(request, f'Файл «{safe_name}» загружен на сервер.')
    return redirect(request.path + '#upload')


def html_guide(request):
    """
    Справочник по HTML для защиты лабораторной работы: на странице показаны
    все используемые теги, атрибуты, формы, таблицы, медиа-элементы и т.д.
    """
    if request.method == 'POST':
        return _handle_upload(request)

    # HTTP-заголовки запроса (без Cookie/Authorization — не показываем секреты)
    hidden = {'cookie', 'authorization'}
    request_headers = sorted(
        (name, value) for name, value in request.headers.items() if name.lower() not in hidden
    )
    return render(request, 'pages/html_guide.html', {
        'request_headers': request_headers,
        'scheme': request.scheme,
        'is_secure': request.is_secure(),
        'upload_extensions': ', '.join(sorted(UPLOAD_ALLOWED_EXTENSIONS)),
    })
