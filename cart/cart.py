"""
Корзина заказа на основе сессии.

Структура в сессии:
    request.session['cart']       = {'<id автомобиля>': <количество суток>, ...}
    request.session['cart_promo'] = 'КОД_ПРОМОКОДА'

«Количество товара» в корзине проката — это количество суток аренды.
"""
import logging
from decimal import Decimal

from car_rental.models import Car
from promos.models import PromoCode

logger = logging.getLogger(__name__)

CART_SESSION_KEY = 'cart'
PROMO_SESSION_KEY = 'cart_promo'
MIN_DAYS = 1
MAX_DAYS = 30
TWO_PLACES = Decimal('0.01')


class Cart:
    """Корзина текущего посетителя (работает и для анонимных пользователей)."""

    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(CART_SESSION_KEY, {})
        self.data = {}
        if isinstance(raw, dict):
            for key, value in raw.items():
                try:
                    self.data[str(int(key))] = max(MIN_DAYS, min(MAX_DAYS, int(value)))
                except (TypeError, ValueError):
                    continue

    # ─── служебное ───────────────────────────────────────────────────────
    def _save(self):
        self.session[CART_SESSION_KEY] = self.data
        self.session.modified = True

    def __len__(self):
        """Количество позиций (разных автомобилей) в корзине."""
        return len(self.data)

    # ─── операции с позициями ────────────────────────────────────────────
    def add(self, car_id, days=1):
        """Добавить автомобиль; если он уже в корзине — прибавить сутки."""
        key = str(car_id)
        if key in self.data:
            self.data[key] = min(MAX_DAYS, self.data[key] + days)
        else:
            self.data[key] = max(MIN_DAYS, min(MAX_DAYS, days))
        logger.debug('Cart.add: car=%s days=%s', car_id, self.data[key])
        self._save()

    def increase(self, car_id):
        """Увеличить количество суток на 1 (не больше MAX_DAYS)."""
        key = str(car_id)
        if key in self.data:
            self.data[key] = min(MAX_DAYS, self.data[key] + 1)
            self._save()

    def decrease(self, car_id):
        """Уменьшить количество суток на 1 (не меньше MIN_DAYS)."""
        key = str(car_id)
        if key in self.data:
            self.data[key] = max(MIN_DAYS, self.data[key] - 1)
            self._save()

    def remove(self, car_id):
        """Удалить автомобиль из корзины."""
        if self.data.pop(str(car_id), None) is not None:
            logger.debug('Cart.remove: car=%s', car_id)
            self._save()

    def clear(self):
        """Полностью очистить корзину (вместе с промокодом)."""
        self.data = {}
        self.session.pop(CART_SESSION_KEY, None)
        self.session.pop(PROMO_SESSION_KEY, None)
        self.session.modified = True

    # ─── содержимое ──────────────────────────────────────────────────────
    def get_items(self):
        """
        Список позиций: [{'car', 'days', 'subtotal'}, ...].
        Автомобили, удалённые из базы, молча убираются из корзины.
        """
        cars = Car.objects.select_related('car_model__body_type', 'car_park').in_bulk(
            [int(key) for key in self.data]
        )
        items = []
        stale = []
        for key, days in self.data.items():
            car = cars.get(int(key))
            if car is None:
                stale.append(key)
                continue
            items.append({
                'car': car,
                'days': days,
                'subtotal': (car.daily_price * days).quantize(TWO_PLACES),
            })
        if stale:
            for key in stale:
                self.data.pop(key, None)
            self._save()
        items.sort(key=lambda item: str(item['car']))
        return items

    # ─── промокод ────────────────────────────────────────────────────────
    @property
    def promo(self):
        """Применённый действующий промокод или None."""
        code = self.session.get(PROMO_SESSION_KEY)
        if not code:
            return None
        promo = PromoCode.objects.filter(code__iexact=code).first()
        if promo is not None and promo.is_currently_valid:
            return promo
        return None

    def apply_promo(self, code):
        """Применить промокод. Возвращает (успех, сообщение)."""
        code = (code or '').strip()
        if not code:
            return False, 'Введите промокод.'
        promo = PromoCode.objects.filter(code__iexact=code).first()
        if promo is None:
            return False, 'Такого промокода не существует.'
        if not promo.is_currently_valid:
            return False, 'Срок действия промокода истёк или промокод неактивен.'
        self.session[PROMO_SESSION_KEY] = promo.code
        self.session.modified = True
        return True, f'Промокод {promo.code} применён: скидка {promo.discount_pct}%.'

    def remove_promo(self):
        self.session.pop(PROMO_SESSION_KEY, None)
        self.session.modified = True

    # ─── суммы ───────────────────────────────────────────────────────────
    def get_totals(self, items=None):
        """Итоги: сумма, скидка по промокоду и сумма к оплате."""
        if items is None:
            items = self.get_items()
        subtotal = sum((item['subtotal'] for item in items), Decimal('0'))
        promo = self.promo
        pct = promo.discount_pct if promo else Decimal('0')
        discount = (subtotal * pct / Decimal('100')).quantize(TWO_PLACES)
        return {
            'subtotal': subtotal.quantize(TWO_PLACES),
            'promo': promo,
            'discount_pct': pct,
            'discount': discount,
            'total': (subtotal - discount).quantize(TWO_PLACES),
            'days_total': sum(item['days'] for item in items),
        }
