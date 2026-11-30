from django.urls import path

from . import api, views

app_name = 'pages'

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contacts/', views.contacts, name='contacts'),
    # ЛР3: таблица сотрудников и её API
    path('contacts/table/', views.contacts_table, name='contacts_table'),
    path('contacts/api/employees/', api.employees_json, name='api_employees'),
    path('contacts/api/employees/add/', api.employee_add, name='api_employee_add'),
    # ЛР3: время показа слайда (только администратор)
    path('slider/delay/', api.slider_delay, name='slider_delay'),
    # ЛР3: страница заданий по JS
    path('lab-js/', views.js_lab, name='js_lab'),
    path('privacy/', views.privacy, name='privacy'),
    path('guide/', views.html_guide, name='html_guide'),
]
