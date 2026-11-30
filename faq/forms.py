from django import forms

from .models import FAQ


class FAQForm(forms.ModelForm):
    class Meta:
        model = FAQ
        fields = ('question', 'answer')
        widgets = {
            'question': forms.TextInput(attrs={
                'placeholder': 'Введите вопрос',
                'class': 'form-input',
                'required': True,
                'minlength': '5',
            }),
            'answer': forms.Textarea(attrs={
                'placeholder': 'Введите ответ',
                'rows': 5,
                'class': 'form-textarea',
                'required': True,
            }),
        }
        labels = {
            'question': 'Вопрос',
            'answer': 'Ответ',
        }
