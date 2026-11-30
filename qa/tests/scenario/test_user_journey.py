"""Сценарный тест: регистрация -> вход -> профиль -> прокат -> отзыв -> выход (вызовы подряд)."""
import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from car_rental.models import Rental
from qa.conftest import make_car
from reviews.models import Review

pytestmark = [pytest.mark.scenario, pytest.mark.django_db]

REGISTER = {
    'username': 'newbie', 'first_name': 'Анна', 'last_name': 'Орлова', 'email': 'anna@example.com',
    'phone': '+375 (29) 555-44-33', 'birth_date': '1995-04-12', 'address': 'Минск',
    'password1': 'Str0ng-Pass-77', 'password2': 'Str0ng-Pass-77',
}


def test_register_login_rent_review_logout(client):
    # Arrange
    car = make_car('90')
    # регистрация (сразу выполняется вход)
    # Act
    response = client.post(reverse('users:register'), REGISTER)
    # Assert
    assert response.status_code == 302 and User.objects.filter(username='newbie').exists()
    assert client.get(reverse('users:profile')).status_code == 200
    # прокат через форму автомобиля
    # Act
    client.post(reverse('car_rental:rent_car', args=[car.pk]),
                {'car': car.pk, 'issue_date': timezone.now().date().isoformat(), 'days_count': 2})
    # Assert
    assert Rental.objects.get().client.user.username == 'newbie'
    # отзыв: появится на сайте только после модерации
    # Act
    client.post(reverse('reviews:add'), {'name': 'Анна', 'rating': '5', 'text': 'Отличный сервис'})
    # Assert
    assert Review.objects.get().is_approved is False
    assert 'Отличный сервис' not in client.get(reverse('reviews:list')).content.decode()
    # выход и повторный вход
    # Act
    client.post(reverse('users:logout'))
    # Assert
    assert client.get(reverse('car_rental:my_rentals')).status_code == 302
    assert client.post(reverse('users:login'), {'username': 'newbie', 'password': 'Str0ng-Pass-77'}).status_code == 302
    assert client.get(reverse('car_rental:my_rentals')).status_code == 200


@pytest.mark.parametrize('field,value,error_field', [
    ('phone', '80291112233', 'phone'), ('birth_date', '2015-01-01', 'birth_date'), ('email', 'bad', 'email'),
])
def test_registration_validation_errors(client, field, value, error_field):
    # Act
    response = client.post(reverse('users:register'), {**REGISTER, field: value})
    # Assert
    assert response.status_code == 200 and error_field in response.context['form'].errors
    assert User.objects.count() == 0


def test_duplicate_email_is_rejected(client):
    # Arrange
    client.post(reverse('users:register'), REGISTER)
    client.post(reverse('users:logout'))
    # Act
    response = client.post(reverse('users:register'), {**REGISTER, 'username': 'other'})
    # Assert
    assert 'email' in response.context['form'].errors


def test_wrong_password_does_not_log_in(client, user):
    # Act
    client.post(reverse('users:login'), {'username': user.username, 'password': 'wrong'})
    # Assert
    assert client.get(reverse('car_rental:my_rentals')).status_code == 302
