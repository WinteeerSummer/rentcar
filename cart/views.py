import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from car_rental.models import Car

from .cart import Cart
from .forms import PaymentForm, PromoForm
from .services import create_rentals_from_cart

logger = logging.getLogger(__name__)


def _redirect_back(request, default):
    """Возврат на страницу, откуда пришёл запрос (параметр next), либо на default."""
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect(default)


def cart_detail(request):
    """Страница корзины: список автомобилей, итоги, промокод."""
    cart = Cart(request)
    items = cart.get_items()
    return render(request, 'cart/cart_detail.html', {
        'items': items,
        'totals': cart.get_totals(items),
        'promo_form': PromoForm(),
    })


@require_POST
def cart_add(request, pk):
    """Добавить автомобиль в корзину."""
    car = get_object_or_404(Car, pk=pk)
    Cart(request).add(car.pk)
    messages.success(request, f'«{car.car_model}» добавлен в корзину.')
    return _redirect_back(request, 'cart:detail')


@require_POST
def cart_increase(request, pk):
    """Увеличить количество суток."""
    Cart(request).increase(pk)
    return redirect('cart:detail')


@require_POST
def cart_decrease(request, pk):
    """Уменьшить количество суток."""
    Cart(request).decrease(pk)
    return redirect('cart:detail')


@require_POST
def cart_remove(request, pk):
    """Удалить автомобиль из корзины."""
    Cart(request).remove(pk)
    messages.info(request, 'Автомобиль удалён из корзины.')
    return redirect('cart:detail')


@require_POST
def cart_clear(request):
    """Очистить корзину."""
    Cart(request).clear()
    messages.info(request, 'Корзина очищена.')
    return redirect('cart:detail')


@require_POST
def cart_promo(request):
    """Применить промокод к корзине."""
    form = PromoForm(request.POST)
    cart = Cart(request)
    if form.is_valid():
        ok, text = cart.apply_promo(form.cleaned_data['code'])
        (messages.success if ok else messages.error)(request, text)
    else:
        messages.error(request, 'Введите промокод.')
    return redirect('cart:detail')


@require_POST
def cart_promo_remove(request):
    """Убрать применённый промокод."""
    Cart(request).remove_promo()
    messages.info(request, 'Промокод удалён.')
    return redirect('cart:detail')


@login_required(login_url='/users/login/')
def payment(request):
    """
    Страница оплаты. Доступна только авторизованным пользователям.
    После успешной «оплаты» создаются записи проката, корзина очищается.
    """
    cart = Cart(request)
    items = cart.get_items()
    if not items:
        messages.info(request, 'Корзина пуста — добавьте автомобиль, чтобы оплатить прокат.')
        return redirect('cart:detail')

    totals = cart.get_totals(items)

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            rentals = create_rentals_from_cart(
                request.user, items, form.cleaned_data['issue_date'], promo=totals['promo']
            )
            cart.clear()
            messages.success(
                request,
                f'Оплата прошла успешно! Оформлено прокатов: {len(rentals)}. '
                f'Сумма к оплате была {totals["total"]} руб.',
            )
            return redirect('car_rental:my_rentals')
        logger.warning('Ошибка в форме оплаты: %s', list(form.errors))
    else:
        form = PaymentForm()

    return render(request, 'cart/payment.html', {
        'items': items,
        'totals': totals,
        'form': form,
    })
