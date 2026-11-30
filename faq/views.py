"""
FAQ — Function-Based Views (CRUD).

Список:   GET  /faq/                   — все пользователи
Создание: GET/POST /faq/create/        — только staff
Редактирование: GET/POST /faq/<pk>/edit/  — только staff
Удаление: GET/POST /faq/<pk>/delete/   — только staff
"""
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import FAQForm
from .models import FAQ

logger = logging.getLogger(__name__)


def faq_list(request):
    """Список всех вопросов — доступен всем."""
    faqs = FAQ.objects.all()
    logger.debug('faq_list: записей = %s', faqs.count())
    return render(request, 'faq/faq_list.html', {'faqs': faqs})


def _require_staff(request):
    """Вспомогательная проверка: только залогиненный staff."""
    if not request.user.is_authenticated:
        raise PermissionDenied
    if not request.user.is_staff:
        raise PermissionDenied


@login_required(login_url='/users/login/')
def faq_create(request):
    """Создание нового вопроса — только staff."""
    _require_staff(request)

    if request.method == 'POST':
        form = FAQForm(request.POST)
        if form.is_valid():
            faq = form.save()
            logger.info('faq_create: создан FAQ #%s пользователем %s', faq.pk, request.user)
            messages.success(request, f'Вопрос «{faq.question[:60]}» добавлен.')
            return redirect('faq:list')
        else:
            logger.warning('faq_create: ошибки формы: %s', form.errors)
    else:
        form = FAQForm()

    return render(request, 'faq/faq_form.html', {
        'form': form,
        'action': 'Добавить вопрос',
        'submit_label': 'Добавить',
    })


@login_required(login_url='/users/login/')
def faq_update(request, pk):
    """Редактирование вопроса — только staff."""
    _require_staff(request)
    faq = get_object_or_404(FAQ, pk=pk)

    if request.method == 'POST':
        form = FAQForm(request.POST, instance=faq)
        if form.is_valid():
            form.save()
            logger.info('faq_update: обновлён FAQ #%s пользователем %s', pk, request.user)
            messages.success(request, 'Вопрос обновлён.')
            return redirect('faq:list')
        else:
            logger.warning('faq_update: ошибки формы: %s', form.errors)
    else:
        form = FAQForm(instance=faq)

    return render(request, 'faq/faq_form.html', {
        'form': form,
        'faq': faq,
        'action': 'Редактировать вопрос',
        'submit_label': 'Сохранить',
    })


@login_required(login_url='/users/login/')
def faq_delete(request, pk):
    """Удаление вопроса — только staff, подтверждение через POST."""
    _require_staff(request)
    faq = get_object_or_404(FAQ, pk=pk)

    if request.method == 'POST':
        question_preview = faq.question[:60]
        faq.delete()
        logger.info('faq_delete: удалён FAQ #%s пользователем %s', pk, request.user)
        messages.success(request, f'Вопрос «{question_preview}» удалён.')
        return redirect('faq:list')

    return render(request, 'faq/faq_confirm_delete.html', {'faq': faq})
