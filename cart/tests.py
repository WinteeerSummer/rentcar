from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from car_rental.models import BodyType, Car, CarModel, CarPark, Client, Discount, Rental
from cart.cart import MAX_DAYS, Cart
from cart.forms import PaymentForm
from cart.services import get_discount_for_promo, get_or_create_client
from promos.models import PromoCode


class FakeSession(dict):
    """Минимальная замена сессии для модульных тестов Cart."""
    modified = False


class FakeRequest:
    def __init__(self):
        self.session = FakeSession()


# ─── Фикстуры ─────────────────────────────────────────────────────────────────

@pytest.fixture
def car(db):
    body = BodyType.objects.create(name='Седан')
    model = CarModel.objects.create(brand='Toyota', model_name='Camry', body_type=body)
    park = CarPark.objects.create(name='Центральный', address='г. Минск')
    return Car.objects.create(
        license_plate='1111 AA-7', car_model=model, car_park=park,
        year=2022, car_value=Decimal('40000'), daily_price=Decimal('100.00'),
    )


@pytest.fixture
def car2(db, car):
    model = CarModel.objects.create(brand='Kia', model_name='Rio', body_type=car.car_model.body_type)
    return Car.objects.create(
        license_plate='2222 BB-7', car_model=model, car_park=car.car_park,
        year=2021, car_value=Decimal('20000'), daily_price=Decimal('50.50'),
    )


@pytest.fixture
def promo(db):
    today = timezone.localdate()
    return PromoCode.objects.create(
        code='SALE10', discount_pct=Decimal('10'), is_active=True,
        valid_from=today - timedelta(days=1), valid_to=today + timedelta(days=30),
    )


@pytest.fixture
def expired_promo(db):
    today = timezone.localdate()
    return PromoCode.objects.create(
        code='OLD20', discount_pct=Decimal('20'), is_active=True,
        valid_from=today - timedelta(days=60), valid_to=today - timedelta(days=30),
    )


def valid_payment_data(**overrides):
    today = timezone.localdate()
    data = {
        'issue_date': today.isoformat(),
        'card_holder': 'ivan ivanov',
        'card_number': '4242 4242 4242 4242',
        'expiry': f'12/{(today.year + 3) % 100:02d}',
        'cvv': '123',
        'agree': 'on',
    }
    data.update(overrides)
    return data


# ─── Класс Cart ───────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCartClass:
    def test_add_new_and_existing(self, car):
        cart = Cart(FakeRequest())
        cart.add(car.pk)
        cart.add(car.pk)
        assert cart.data == {str(car.pk): 2}
        assert len(cart) == 1

    def test_increase_decrease_bounds(self, car):
        cart = Cart(FakeRequest())
        cart.add(car.pk)
        cart.decrease(car.pk)
        assert cart.data[str(car.pk)] == 1          # не меньше 1
        for _ in range(MAX_DAYS + 5):
            cart.increase(car.pk)
        assert cart.data[str(car.pk)] == MAX_DAYS   # не больше MAX_DAYS

    def test_increase_decrease_unknown_car_ignored(self):
        cart = Cart(FakeRequest())
        cart.increase(999)
        cart.decrease(999)
        cart.remove(999)
        assert len(cart) == 0

    def test_remove_and_clear(self, car, car2):
        cart = Cart(FakeRequest())
        cart.add(car.pk)
        cart.add(car2.pk)
        cart.remove(car.pk)
        assert list(cart.data) == [str(car2.pk)]
        cart.clear()
        assert len(cart) == 0

    def test_broken_session_data_is_ignored(self):
        request = FakeRequest()
        request.session['cart'] = {'abc': 1, '5': 'x', '7': 3}
        assert Cart(request).data == {'7': 3}
        request.session['cart'] = 'garbage'
        assert Cart(request).data == {}

    def test_items_and_totals(self, car, car2):
        cart = Cart(FakeRequest())
        cart.add(car.pk, days=3)
        cart.add(car2.pk, days=2)
        items = cart.get_items()
        assert sorted(i['days'] for i in items) == [2, 3]
        totals = cart.get_totals(items)
        assert totals['subtotal'] == Decimal('401.00')   # 100*3 + 50.5*2
        assert totals['total'] == Decimal('401.00')
        assert totals['days_total'] == 5

    def test_stale_car_removed(self, car):
        request = FakeRequest()
        request.session['cart'] = {str(car.pk): 1, '99999': 2}
        cart = Cart(request)
        assert len(cart.get_items()) == 1
        assert '99999' not in cart.data

    def test_promo_apply_and_totals(self, car, promo):
        cart = Cart(FakeRequest())
        cart.add(car.pk, days=2)
        ok, text = cart.apply_promo('sale10')          # регистр не важен
        assert ok and 'SALE10' in text
        totals = cart.get_totals()
        assert totals['discount'] == Decimal('20.00')
        assert totals['total'] == Decimal('180.00')
        cart.remove_promo()
        assert cart.promo is None

    @pytest.mark.parametrize('code, expected', [
        ('', 'Введите промокод'),
        ('NOPE', 'не существует'),
        ('OLD20', 'истёк'),
    ])
    def test_promo_rejected(self, expired_promo, code, expected):
        ok, text = Cart(FakeRequest()).apply_promo(code)
        assert not ok and expected in text


# ─── Представления корзины ────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCartViews:
    def test_empty_cart_page(self, client):
        response = client.get(reverse('cart:detail'))
        assert response.status_code == 200
        assert 'Корзина пуста' in response.content.decode()

    def test_add_requires_post(self, client, car):
        assert client.get(reverse('cart:add', args=[car.pk])).status_code == 405

    def test_add_unknown_car_404(self, client):
        assert client.post(reverse('cart:add', args=[424242])).status_code == 404

    def test_add_and_show(self, client, car):
        response = client.post(reverse('cart:add', args=[car.pk]))
        assert response.status_code == 302
        assert response.url == reverse('cart:detail')
        page = client.get(reverse('cart:detail')).content.decode()
        assert 'Toyota Camry' in page
        assert 'Оплатить' in page
        assert 'Удалить из корзины' in page

    def test_add_redirects_back_only_to_local_urls(self, client, car):
        ok = client.post(reverse('cart:add', args=[car.pk]), {'next': '/cars/'})
        assert ok.url == '/cars/'
        evil = client.post(reverse('cart:add', args=[car.pk]), {'next': 'https://evil.example.com/'})
        assert evil.url == reverse('cart:detail')

    def test_increase_decrease_remove_clear(self, client, car):
        client.post(reverse('cart:add', args=[car.pk]))
        client.post(reverse('cart:increase', args=[car.pk]))
        assert client.session['cart'][str(car.pk)] == 2
        client.post(reverse('cart:decrease', args=[car.pk]))
        assert client.session['cart'][str(car.pk)] == 1
        client.post(reverse('cart:remove', args=[car.pk]))
        assert str(car.pk) not in client.session.get('cart', {})
        client.post(reverse('cart:add', args=[car.pk]))
        client.post(reverse('cart:clear'))
        assert not client.session.get('cart')

    def test_promo_flow(self, client, car, promo):
        client.post(reverse('cart:add', args=[car.pk]))
        client.post(reverse('cart:promo'), {'code': 'SALE10'})
        page = client.get(reverse('cart:detail')).content.decode()
        assert 'SALE10' in page
        client.post(reverse('cart:promo_remove'))
        assert 'cart_promo' not in client.session

    def test_promo_invalid_shows_error(self, client, car):
        client.post(reverse('cart:add', args=[car.pk]))
        response = client.post(reverse('cart:promo'), {'code': 'BAD'}, follow=True)
        assert 'не существует' in response.content.decode()

    def test_promo_empty_code(self, client, car):
        response = client.post(reverse('cart:promo'), {'code': ''}, follow=True)
        assert 'Введите промокод' in response.content.decode()

    def test_cart_count_in_header(self, client, car):
        client.post(reverse('cart:add', args=[car.pk]))
        response = client.get(reverse('pages:home'))
        assert response.context['cart_count'] == 1

    def test_car_detail_has_add_to_cart(self, client, car, monkeypatch):
        monkeypatch.setattr('car_rental.views.fetch_exchange_rates', lambda: None)
        response = client.get(reverse('car_rental:car_detail', args=[car.pk]))
        assert 'Добавить в корзину' in response.content.decode()


# ─── Оплата ───────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestPayment:
    def test_anonymous_redirected_to_login(self, client, car):
        client.post(reverse('cart:add', args=[car.pk]))
        response = client.get(reverse('cart:payment'))
        assert response.status_code == 302
        assert '/users/login/' in response.url

    def test_empty_cart_redirects_to_cart(self, auth_client):
        response = auth_client.get(reverse('cart:payment'))
        assert response.status_code == 302
        assert response.url == reverse('cart:detail')

    def test_get_shows_form_and_totals(self, auth_client, car):
        auth_client.post(reverse('cart:add', args=[car.pk]))
        response = auth_client.get(reverse('cart:payment'))
        assert response.status_code == 200
        page = response.content.decode()
        assert 'Оплата банковской картой' in page
        assert '100,00' in page or '100.00' in page

    def test_invalid_card_shows_errors(self, auth_client, car):
        auth_client.post(reverse('cart:add', args=[car.pk]))
        response = auth_client.post(reverse('cart:payment'), valid_payment_data(card_number='1234'))
        assert response.status_code == 200
        assert 'Номер карты должен состоять из 16 цифр' in response.content.decode()
        assert Rental.objects.count() == 0

    def test_successful_payment_creates_rentals(self, auth_client, user, car, car2):
        auth_client.post(reverse('cart:add', args=[car.pk]))
        auth_client.post(reverse('cart:increase', args=[car.pk]))
        auth_client.post(reverse('cart:add', args=[car2.pk]))
        response = auth_client.post(reverse('cart:payment'), valid_payment_data())
        assert response.status_code == 302
        assert response.url == reverse('car_rental:my_rentals')
        assert Rental.objects.count() == 2
        rental = Rental.objects.get(car=car)
        assert rental.days_count == 2
        assert rental.total_sum == Decimal('200.00')
        assert Client.objects.filter(user=user).exists()
        assert not auth_client.session.get('cart')

    def test_payment_with_promo_applies_discount(self, auth_client, car, promo):
        auth_client.post(reverse('cart:add', args=[car.pk]))
        auth_client.post(reverse('cart:promo'), {'code': 'SALE10'})
        auth_client.post(reverse('cart:payment'), valid_payment_data())
        rental = Rental.objects.get()
        assert rental.discount.percentage == Decimal('10')
        assert rental.total_sum == Decimal('90.00')


@pytest.mark.django_db
class TestPaymentForm:
    @pytest.mark.parametrize('field, value', [
        ('card_holder', 'Иван Иванов'),
        ('card_holder', 'A1'),
        ('card_number', '4242 4242 4242'),
        ('card_number', 'abcd efgh ijkl mnop'),
        ('expiry', '13/30'),
        ('expiry', '1/30'),
        ('expiry', '01/20'),
        ('cvv', '12'),
        ('cvv', 'abc'),
        ('issue_date', '2000-01-01'),
        ('agree', ''),
    ])
    def test_invalid_values(self, field, value):
        data = valid_payment_data(**{field: value})
        if field == 'agree':
            data.pop('agree')
        form = PaymentForm(data)
        assert not form.is_valid()
        assert field in form.errors

    def test_valid_data_is_normalised(self):
        form = PaymentForm(valid_payment_data(card_holder='  ivan   ivanov '))
        assert form.is_valid(), form.errors
        assert form.cleaned_data['card_holder'] == 'IVAN IVANOV'
        assert form.cleaned_data['card_number'] == '4242424242424242'


# ─── Сервисы ──────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestServices:
    def test_get_or_create_client_is_idempotent(self, user):
        first = get_or_create_client(user)
        second = get_or_create_client(user)
        assert first.pk == second.pk

    def test_discount_for_promo_reused(self, promo):
        a = get_discount_for_promo(promo)
        b = get_discount_for_promo(promo)
        assert a.pk == b.pk
        assert Discount.objects.count() == 1
        assert get_discount_for_promo(None) is None
