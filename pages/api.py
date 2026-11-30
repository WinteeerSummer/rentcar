"""
ЛР3: JSON-API для таблицы сотрудников и настройки слайдера.

  GET  /contacts/api/employees/      — список сотрудников (данные грузятся с сервера через fetch)
  POST /contacts/api/employees/add/  — добавить сотрудника (только сотрудник is_staff)
  POST /slider/delay/                — изменить время показа слайда (только сотрудник is_staff)

Проверки URL и телефона повторяют проверки в static/js/staff-table.js:
клиентская проверка нужна для удобства, серверная — для безопасности.
"""
import json
import logging
import re

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import Employee, SliderSetting

logger = logging.getLogger(__name__)

# URL должен начинаться с http:// или https:// и заканчиваться на .php или .html
SITE_URL_RE = re.compile(r'^https?://\S+\.(php|html)$', re.IGNORECASE)

# Допустимые телефоны: 80291112233, 8 (029) 1112233, +375 (29) 111-22-33, +375 29 111 22 33.
# Код оператора — 25, 29, 33 или 44; остальные цифры — с пробелами/дефисами или без.
_CODE = r'(?:25|29|33|44)'
PHONE_RE = re.compile(
    r'^(?:\+375[\s-]?\(?' + _CODE + r'\)?|8[\s-]?\(?0[\s-]?' + _CODE + r'\)?)'
    r'[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}$'
)

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def is_valid_site_url(value):
    return bool(SITE_URL_RE.match(value or ''))


def normalize_phone(value):
    """Возвращает телефон в формате +375 (29) 111-22-33 или None, если номер невалиден."""
    value = (value or '').strip()
    if not PHONE_RE.match(value):
        return None
    national = re.sub(r'\D', '', value)[-9:]           # 9 цифр без кода страны
    return f'+375 ({national[:2]}) {national[2:5]}-{national[5:7]}-{national[7:]}'


def employee_to_dict(employee):
    """Сотрудник → словарь для JSON (то, что показывает таблица)."""
    if employee.photo:
        photo = employee.photo.url
    else:
        photo = employee.photo_url
    return {
        'id': employee.pk,
        'last_name': employee.last_name,
        'full_name': employee.full_name,
        'description': employee.description or employee.position,
        'phone': employee.phone,
        'email': employee.email,
        'photo': photo,
    }


def _forbidden():
    return JsonResponse(
        {'ok': False, 'error': 'Добавлять сотрудников в базу может только сотрудник сайта.'}, status=403)


@require_GET
def employees_json(request):
    """Все сотрудники — таблица на странице получает их одним запросом."""
    data = [employee_to_dict(e) for e in Employee.objects.order_by('pk')]
    return JsonResponse({'ok': True, 'employees': data})


def _read_payload(request):
    """Тело запроса: JSON (fetch) или обычная форма."""
    if request.content_type == 'application/json':
        try:
            payload = json.loads(request.body.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            return None
        return payload if isinstance(payload, dict) else None
    return request.POST


@require_POST
def employee_add(request):
    """Создаёт сотрудника в базе данных и возвращает его строку для таблицы."""
    if not (request.user.is_authenticated and request.user.is_staff):
        return _forbidden()
    payload = _read_payload(request)
    if payload is None:
        return JsonResponse({'ok': False, 'errors': {'__all__': 'Некорректный JSON.'}}, status=400)

    full_name = ' '.join(str(payload.get('full_name', '')).split())
    photo_url = str(payload.get('photo_url', '')).strip()
    description = str(payload.get('description', '')).strip()
    phone_raw = str(payload.get('phone', '')).strip()
    email = str(payload.get('email', '')).strip()

    errors = {}
    parts = full_name.split(' ')
    if len(parts) < 2 or len(parts) > 3 or not all(re.fullmatch(r'[^\W\d_]+(?:-[^\W\d_]+)?', p) for p in parts):
        errors['full_name'] = 'Введите ФИО: фамилия, имя и (по желанию) отчество, только буквы.'
    if photo_url and not is_valid_site_url(photo_url):
        errors['photo_url'] = 'URL должен начинаться с http:// или https:// и заканчиваться на .php или .html.'
    if not description:
        errors['description'] = 'Опишите выполняемые работы.'
    phone = normalize_phone(phone_raw)
    if phone is None:
        errors['phone'] = 'Телефон: 80291112233, 8 (029) 1112233, +375 (29) 111-22-33 или +375 29 111 22 33.'
    if email and not EMAIL_RE.match(email):
        errors['email'] = 'Введите корректный адрес электронной почты.'
    if errors:
        return JsonResponse({'ok': False, 'errors': errors}, status=400)

    last_name, first_name = parts[0], parts[1]
    patronymic = parts[2] if len(parts) == 3 else ''
    next_order = (Employee.objects.order_by('-order').values_list('order', flat=True).first() or 0) + 1
    employee = Employee.objects.create(
        last_name=last_name, first_name=first_name, patronymic=patronymic,
        position='Сотрудник', description=description, phone=phone, email=email,
        photo_url=photo_url, order=next_order,
    )
    logger.info('employee_add: создан сотрудник pk=%s пользователем %s', employee.pk, request.user)
    return JsonResponse({'ok': True, 'employee': employee_to_dict(employee)}, status=201)


@require_POST
def slider_delay(request):
    """Меняет время показа слайда. Доступно только сотруднику сайта (администратору)."""
    if not (request.user.is_authenticated and request.user.is_staff):
        return _forbidden()
    payload = _read_payload(request)
    if payload is None:
        return JsonResponse({'ok': False, 'error': 'Некорректный запрос.'}, status=400)
    try:
        delay = int(str(payload.get('delay', '')).strip())
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Время должно быть целым числом секунд.'}, status=400)
    if not 1 <= delay <= 60:
        return JsonResponse({'ok': False, 'error': 'Время показа — от 1 до 60 секунд.'}, status=400)
    setting = SliderSetting.load()
    setting.delay = delay
    setting.save(update_fields=['delay'])
    logger.info('slider_delay: %s сек (пользователь %s)', delay, request.user)
    return JsonResponse({'ok': True, 'delay': delay})
