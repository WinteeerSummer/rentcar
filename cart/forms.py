import re
from datetime import date

from django import forms
from django.utils import timezone

EXPIRY_RE = re.compile(r'^(0[1-9]|1[0-2])/(\d{2})$')


class PromoForm(forms.Form):
    code = forms.CharField(
        max_length=50,
        label='Промокод',
        widget=forms.TextInput(attrs={
            'placeholder': 'Например, SUMMER2026',
            'autocomplete': 'off',
        }),
    )


class PaymentForm(forms.Form):
    """
    Учебная имитация оплаты. Данные карты никуда не сохраняются и не передаются —
    форма только проверяет формат введённых значений (серверная + HTML5-валидация).
    """
    issue_date = forms.DateField(
        label='Дата выдачи автомобилей',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'required': True}),
    )
    card_holder = forms.CharField(
        max_length=60,
        min_length=3,
        label='Владелец карты',
        widget=forms.TextInput(attrs={
            'placeholder': 'IVAN IVANOV',
            'autocomplete': 'cc-name',
            'required': True,
            'minlength': '3',
            'pattern': '[A-Za-z ]{3,60}',
            'title': 'Только латинские буквы и пробел',
        }),
    )
    card_number = forms.CharField(
        max_length=19,
        label='Номер карты',
        widget=forms.TextInput(attrs={
            'placeholder': '1234 5678 9012 3456',
            'autocomplete': 'cc-number',
            'inputmode': 'numeric',
            'required': True,
            'pattern': '[0-9 ]{16,19}',
            'title': '16 цифр, можно через пробел',
        }),
    )
    expiry = forms.CharField(
        max_length=5,
        label='Срок действия',
        widget=forms.TextInput(attrs={
            'placeholder': 'ММ/ГГ',
            'autocomplete': 'cc-exp',
            'required': True,
            'pattern': '(0[1-9]|1[0-2])/[0-9]{2}',
            'title': 'Формат ММ/ГГ, например 08/29',
        }),
    )
    cvv = forms.CharField(
        max_length=3,
        min_length=3,
        label='CVV',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'off',
            'inputmode': 'numeric',
            'required': True,
            'pattern': '[0-9]{3}',
            'title': 'Три цифры на обороте карты',
        }),
    )
    agree = forms.BooleanField(
        label='Я согласен с условиями проката и политикой конфиденциальности',
        error_messages={'required': 'Необходимо согласиться с условиями проката.'},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['issue_date'].initial = timezone.localdate()
        self.fields['issue_date'].widget.attrs['min'] = timezone.localdate().isoformat()

    def clean_issue_date(self):
        issue_date = self.cleaned_data['issue_date']
        if issue_date < timezone.localdate():
            raise forms.ValidationError('Дата выдачи не может быть в прошлом.')
        return issue_date

    def clean_card_holder(self):
        value = ' '.join(self.cleaned_data['card_holder'].split())
        if not re.fullmatch(r'[A-Za-z ]{3,60}', value):
            raise forms.ValidationError('Укажите имя латинскими буквами, как на карте.')
        return value.upper()

    def clean_card_number(self):
        digits = self.cleaned_data['card_number'].replace(' ', '')
        if not (digits.isdigit() and len(digits) == 16):
            raise forms.ValidationError('Номер карты должен состоять из 16 цифр.')
        return digits

    def clean_expiry(self):
        value = self.cleaned_data['expiry'].strip()
        match = EXPIRY_RE.match(value)
        if not match:
            raise forms.ValidationError('Введите срок действия в формате ММ/ГГ.')
        month, year = int(match.group(1)), 2000 + int(match.group(2))
        today = date.today()
        if (year, month) < (today.year, today.month):
            raise forms.ValidationError('Срок действия карты истёк.')
        return value

    def clean_cvv(self):
        value = self.cleaned_data['cvv']
        if not value.isdigit():
            raise forms.ValidationError('CVV состоит из трёх цифр.')
        return value
