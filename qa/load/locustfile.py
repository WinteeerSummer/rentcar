"""Сценарий Locust (запускается на ПК пользователя: pip install locust).
  locust -f qa/load/locustfile.py --host http://127.0.0.1:8000 --users 20 --spawn-rate 2 --run-time 1m --headless --csv qa/results/locust
Тот же профиль, что и в loadtest.py: посетитель листает главную, каталог, карточки, ищет, читает FAQ.
"""
import random

from locust import HttpUser, between, task


class Visitor(HttpUser):
    wait_time = between(0.25, 0.75)   # think time 0,5 с ± 50 %

    @task(30)
    def home(self):
        self.client.get('/', name='/')

    @task(30)
    def catalog(self):
        self.client.get('/cars/', name='/cars/')

    @task(20)
    def car_card(self):
        self.client.get(f'/cars/{random.randint(1, 24)}/', name='/cars/[id]/')

    @task(8)
    def search(self):
        self.client.get('/cars/?q=Audi', name='/cars/?q=')

    @task(6)
    def faq(self):
        self.client.get('/faq/', name='/faq/')

    @task(4)
    def employees_api(self):
        self.client.get('/contacts/api/employees/', name='/contacts/api/employees/')

    @task(2)
    def news(self):
        self.client.get('/news/', name='/news/')
