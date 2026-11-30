from django.urls import path

from .views import faq_list, faq_create, faq_update, faq_delete

app_name = 'faq'

urlpatterns = [
    # Read — список всех вопросов
    path('', faq_list, name='list'),

    # Create
    path('create/', faq_create, name='create'),

    # Update
    path('<int:pk>/edit/', faq_update, name='edit'),

    # Delete
    path('<int:pk>/delete/', faq_delete, name='delete'),
]
