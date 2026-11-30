"""Тесты ЛР3: API таблицы сотрудников, настройка слайдера, страницы с JavaScript, пагинация каталога."""
import json
from decimal import Decimal

import pytest
from django.urls import reverse

from car_rental.models import BodyType, Car, CarModel, CarPark
from pages.api import is_valid_site_url, normalize_phone
from pages.models import Employee, SliderSetting


def post_json(client, url, data):
    return client.post(url, data=json.dumps(data), content_type='application/json')


VALID = {
    'full_name': 'Сидоров Олег Павлович',
    'photo_url': 'https://example.com/photo.html',
    'description': 'Выдача автомобилей',
    'phone': '+375 29 111 22 33',
    'email': 'oleg@example.com',
}


# ─── Проверки ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('value', ['80291112233', '8 (029) 1112233', '+375 (29) 111-22-33', '+375 29 111 22 33'])
def test_phone_formats_from_task(value):
    assert normalize_phone(value) == '+375 (29) 111-22-33'


@pytest.mark.parametrize('value', ['', 'abc', '+375 (99) 111-22-33', '12345', '+7 912 111 22 33'])
def test_phone_invalid(value):
    assert normalize_phone(value) is None


@pytest.mark.parametrize('value,ok', [
    ('https://site.by/index.html', True), ('http://a.b/c.php', True), ('HTTP://A.B/C.PHP', True),
    ('ftp://a.b/c.html', False), ('https://a.b/c.png', False), ('site.html', False), ('', False),
])
def test_site_url(value, ok):
    assert is_valid_site_url(value) is ok


# ─── Список сотрудников ───────────────────────────────────────────────────────

@pytest.mark.django_db
def test_employees_json_lists_all(client):
    Employee.objects.create(
        last_name='Иванов', first_name='Иван', position='Директор', phone='+375 (29) 111-22-33', email='a@b.by')
    response = client.get(reverse('pages:api_employees'))
    assert response.status_code == 200
    data = response.json()
    assert data['ok'] is True
    assert len(data['employees']) == 1
    assert data['employees'][0]['full_name'].startswith('Иванов')


@pytest.mark.django_db
def test_employees_json_rejects_post(client):
    assert client.post(reverse('pages:api_employees')).status_code == 405


# ─── Добавление сотрудника ────────────────────────────────────────────────────

@pytest.mark.django_db
def test_employee_add_anonymous_forbidden(client):
    response = post_json(client, reverse('pages:api_employee_add'), VALID)
    assert response.status_code == 403
    assert Employee.objects.count() == 0


@pytest.mark.django_db
def test_employee_add_regular_user_forbidden(auth_client):
    assert post_json(auth_client, reverse('pages:api_employee_add'), VALID).status_code == 403


@pytest.mark.django_db
def test_employee_add_staff_creates(staff_client):
    response = post_json(staff_client, reverse('pages:api_employee_add'), VALID)
    assert response.status_code == 201
    body = response.json()
    assert body['ok'] is True
    assert body['employee']['phone'] == '+375 (29) 111-22-33'
    employee = Employee.objects.get()
    assert employee.last_name == 'Сидоров' and employee.photo_url == VALID['photo_url']


@pytest.mark.django_db
@pytest.mark.parametrize('field,value', [
    ('full_name', 'Сидоров'), ('full_name', 'Сидоров 123'), ('photo_url', 'https://a.b/c.png'),
    ('description', ''), ('phone', '123'), ('email', 'not-an-email'),
])
def test_employee_add_validation(staff_client, field, value):
    data = dict(VALID, **{field: value})
    response = post_json(staff_client, reverse('pages:api_employee_add'), data)
    assert response.status_code == 400
    assert field in response.json()['errors']
    assert Employee.objects.count() == 0


@pytest.mark.django_db
def test_employee_add_bad_json(staff_client):
    response = staff_client.post(reverse('pages:api_employee_add'), data='{oops', content_type='application/json')
    assert response.status_code == 400


@pytest.mark.django_db
def test_employee_add_form_encoded_photo_optional(staff_client):
    data = {k: v for k, v in VALID.items() if k != 'photo_url'}
    assert staff_client.post(reverse('pages:api_employee_add'), data).status_code == 201


# ─── Время показа слайда ──────────────────────────────────────────────────────

@pytest.mark.django_db
def test_slider_setting_default():
    assert SliderSetting.load().delay == 5


@pytest.mark.django_db
def test_slider_delay_staff_changes(staff_client):
    response = post_json(staff_client, reverse('pages:slider_delay'), {'delay': 9})
    assert response.status_code == 200 and response.json()['delay'] == 9
    assert SliderSetting.load().delay == 9


@pytest.mark.django_db
@pytest.mark.parametrize('value', [0, 61, 'abc', ''])
def test_slider_delay_invalid(staff_client, value):
    assert post_json(staff_client, reverse('pages:slider_delay'), {'delay': value}).status_code == 400


@pytest.mark.django_db
def test_slider_delay_non_staff_forbidden(auth_client, client):
    assert post_json(auth_client, reverse('pages:slider_delay'), {'delay': 9}).status_code == 403
    assert post_json(client, reverse('pages:slider_delay'), {'delay': 9}).status_code == 403
    assert SliderSetting.load().delay == 5


@pytest.mark.django_db
def test_home_slider_attributes_and_admin_form(staff_client):
    from django.test import Client
    client = Client()  # анонимный посетитель (fixture client — тот же, что staff_client)
    SliderSetting.objects.update_or_create(pk=1, defaults={'delay': 7})
    html = client.get(reverse('pages:home')).content.decode()
    assert 'data-slider' in html and 'data-delay="7"' in html
    assert 'data-slider-delay-form' not in html            # обычному посетителю формы нет
    staff_html = staff_client.get(reverse('pages:home')).content.decode()
    assert 'data-slider-delay-form' in staff_html


# ─── Страницы ЛР3 ─────────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_contacts_table_page(client):
    html = client.get(reverse('pages:contacts_table')).content.decode()
    assert 'data-staff-table' in html and 'staff-table.js' in html
    assert 'Премировать' in html and 'Добавить в таблицу' in html


@pytest.mark.django_db
def test_js_lab_page(client):
    response = client.get(reverse('pages:js_lab'))
    html = response.content.decode()
    assert response.status_code == 200
    for needle in ('gen-toggle', 'series-canvas', 'data-scroll-stage', 'api-battery', 'data-worker-panel="prototype"'):
        assert needle in html
    assert 'chart' in html.lower()


@pytest.mark.django_db
def test_base_has_theme_age_gate_and_scripts(client):
    html = client.get(reverse('pages:home')).content.decode()
    for needle in ('data-theme-toggle', 'id="age-gate"', 'theme.js', 'age-gate.js', 'slider.js', 'tilt.js',
                   'preloader.js', 'lr3.css'):
        assert needle in html


# ─── Пагинация каталога ───────────────────────────────────────────────────────

@pytest.fixture
def ten_cars(db):
    body = BodyType.objects.create(name='Седан')
    model = CarModel.objects.create(brand='Kia', model_name='Rio', body_type=body)
    park = CarPark.objects.create(name='Парк', address='Минск')
    for i in range(10):
        Car.objects.create(
            license_plate=f'{1000 + i} AA-7', car_model=model, car_park=park,
            year=2022, car_value=Decimal('30000'), daily_price=Decimal('100.00'),
        )


@pytest.mark.django_db
def test_catalog_default_three_per_page(client, ten_cars):
    response = client.get(reverse('car_rental:car_list'))
    assert len(response.context['object_list']) == 3
    assert response.context['paginator'].num_pages == 4


@pytest.mark.django_db
@pytest.mark.parametrize('value,expected', [('6', 6), ('12', 10), ('5', 3), ('abc', 3)])
def test_catalog_per_page(client, ten_cars, value, expected):
    response = client.get(reverse('car_rental:car_list'), {'per_page': value})
    assert len(response.context['object_list']) == expected
