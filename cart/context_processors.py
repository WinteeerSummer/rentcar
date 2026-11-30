import logging

from .cart import Cart

logger = logging.getLogger(__name__)


def cart_summary(request):
    """Количество позиций в корзине — для значка в шапке сайта."""
    try:
        return {'cart_count': len(Cart(request))}
    except Exception:  # сессия недоступна (например, нет БД) — не ломаем страницу
        logger.debug('cart_summary: не удалось прочитать корзину', exc_info=True)
        return {'cart_count': 0}
