from django.urls import path, re_path

from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_detail, name='detail'),

    # Операции над позициями корзины (только POST)
    # re_path: pk — целое число (регулярное выражение для связи URL и view)
    re_path(r'^add/(?P<pk>[0-9]+)/$', views.cart_add, name='add'),
    re_path(r'^increase/(?P<pk>[0-9]+)/$', views.cart_increase, name='increase'),
    re_path(r'^decrease/(?P<pk>[0-9]+)/$', views.cart_decrease, name='decrease'),
    re_path(r'^remove/(?P<pk>[0-9]+)/$', views.cart_remove, name='remove'),
    path('clear/', views.cart_clear, name='clear'),

    # Промокод
    path('promo/', views.cart_promo, name='promo'),
    path('promo/remove/', views.cart_promo_remove, name='promo_remove'),

    # Оплата
    path('payment/', views.payment, name='payment'),
]
