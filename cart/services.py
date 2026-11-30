import logging

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction

from car_rental.models import Client, Discount, Rental

logger = logging.getLogger(__name__)


def get_or_create_client(user):
    """
    Возвращает профиль клиента проката для пользователя.
    Если профиля клиента ещё нет — создаёт его, беря телефон, дату рождения и
    адрес из профиля пользователя (users.Profile), если он есть.
    """
    defaults = {
        'last_name': user.last_name or 'Не указана',
        'first_name': user.first_name or 'Не указано',
        'address': '',
        'phone': '+375 (29) 000-00-00',
        'birth_date': '2000-01-01',
    }
    try:
        profile = user.profile
    except ObjectDoesNotExist:
        profile = None
    if profile is not None:
        defaults['phone'] = profile.phone or defaults['phone']
        defaults['birth_date'] = profile.birth_date or defaults['birth_date']
        defaults['address'] = profile.address or defaults['address']
    client, _ = Client.objects.get_or_create(user=user, defaults=defaults)
    return client


def get_discount_for_promo(promo):
    """Скидка (car_rental.Discount), соответствующая промокоду; создаётся при необходимости."""
    if promo is None:
        return None
    name = f'Промокод {promo.code}'
    discount = Discount.objects.filter(name=name, percentage=promo.discount_pct).first()
    if discount is None:
        discount = Discount.objects.create(name=name, percentage=promo.discount_pct)
    return discount


@transaction.atomic
def create_rentals_from_cart(user, items, issue_date, promo=None):
    """Оформляет прокаты по позициям корзины. Возвращает список созданных Rental."""
    client = get_or_create_client(user)
    discount = get_discount_for_promo(promo)
    rentals = []
    for item in items:
        rental = Rental.objects.create(
            car=item['car'],
            client=client,
            discount=discount,
            issue_date=issue_date,
            days_count=item['days'],
        )
        rentals.append(rental)
    logger.info('Оплачена корзина: user=%s, прокатов=%s', user, len(rentals))
    return rentals
