"""Наполнение тестовой БД для Postman и нагрузочных прогонов.

  QA_DB=/tmp/qa.sqlite3 DJANGO_SETTINGS_MODULE=qa.tools.qa_settings python qa/tools/seed_qa.py
Создаёт: клиента qa_client / QaPass-12345, сотрудника qa_staff / QaPass-12345, 24 автомобиля, промокод QA10.
"""
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qa.tools.qa_settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth.models import User  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.utils import timezone  # noqa: E402

from car_rental.models import BodyType, Car, CarModel, CarPark, Client, Rental  # noqa: E402
from promos.models import PromoCode  # noqa: E402
from users.models import Profile  # noqa: E402

PASSWORD = 'QaPass-12345'


def main():
    call_command('migrate', verbosity=0)
    client_user, _ = User.objects.get_or_create(username='qa_client', defaults=dict(
        first_name='Иван', last_name='Клиентов', email='qa_client@example.com'))
    client_user.set_password(PASSWORD)
    client_user.save()
    staff, _ = User.objects.get_or_create(username='qa_staff', defaults=dict(
        first_name='Сергей', last_name='Сотрудников', email='qa_staff@example.com', is_staff=True))
    staff.set_password(PASSWORD)
    staff.save()
    Profile.objects.get_or_create(user=client_user, defaults=dict(
        phone='+375 (29) 111-22-33', birth_date=date(1990, 5, 17), address='Минск'))
    park, _ = CarPark.objects.get_or_create(name='Центральный', defaults=dict(address='Минск, ул. Ленина, 1'))
    bodies = [BodyType.objects.get_or_create(name=n)[0] for n in ('Седан', 'Хэтчбек', 'Кроссовер', 'Универсал')]
    brands = ['Audi', 'BMW', 'Ford', 'Volvo', 'Skoda', 'Kia']
    for i in range(24):
        model, _ = CarModel.objects.get_or_create(brand=brands[i % 6], model_name=f'M{i + 1}',
                                                  defaults=dict(body_type=bodies[i % 4]))
        Car.objects.get_or_create(license_plate=f'{1000 + i} QA-7', defaults=dict(
            car_model=model, car_park=park, year=2015 + i % 9, car_value=Decimal('20000'),
            daily_price=Decimal(40 + (i * 7) % 90)))
    today = timezone.now().date()
    PromoCode.objects.get_or_create(code='QA10', defaults=dict(
        discount_pct=Decimal('10'), is_active=True, valid_from=today - timedelta(days=1), valid_to=today + timedelta(days=365)))
    PromoCode.objects.get_or_create(code='QAOLD', defaults=dict(
        discount_pct=Decimal('5'), is_active=True, valid_from=today - timedelta(days=30), valid_to=today - timedelta(days=1)))
    other, _ = User.objects.get_or_create(username='qa_other', defaults=dict(
        first_name='Пётр', last_name='Посторонний', email='qa_other@example.com'))
    other.set_password(PASSWORD)
    other.save()
    other_client, _ = Client.objects.get_or_create(user=other, defaults=dict(
        last_name='Посторонний', first_name='Пётр', address='Брест', phone='+375 (33) 222-33-44', birth_date=date(1985, 3, 3)))
    if not Rental.objects.filter(client=other_client).exists():
        for car in Car.objects.all()[5:7]:
            Rental.objects.create(car=car, client=other_client, issue_date=today + timedelta(days=9), days_count=2)
    client_profile, _ = Client.objects.get_or_create(user=client_user, defaults=dict(
        last_name='Клиентов', first_name='Иван', address='Минск', phone='+375 (29) 111-22-33', birth_date=date(1990, 5, 17)))
    if not Rental.objects.filter(client=client_profile).exists():
        for car in Car.objects.all()[:5]:
            Rental.objects.create(car=car, client=client_profile, issue_date=today + timedelta(days=2), days_count=3)
    print(f'ok: cars={Car.objects.count()} users={User.objects.count()} rentals={Rental.objects.count()}')


if __name__ == '__main__':
    main()
