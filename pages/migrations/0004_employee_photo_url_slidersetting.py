from django.core import validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pages', '0003_companyinfo_certificate'),
    ]

    operations = [
        migrations.AddField(
            model_name='employee',
            name='photo_url',
            field=models.URLField(blank=True, help_text='Заполняется формой добавления сотрудника в таблицу (ЛР3)', max_length=300, verbose_name='Ссылка на фото'),
        ),
        migrations.CreateModel(
            name='SliderSetting',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('delay', models.PositiveSmallIntegerField(default=5, validators=[validators.MinValueValidator(1), validators.MaxValueValidator(60)], verbose_name='Время показа слайда, сек')),
            ],
            options={
                'verbose_name': 'Настройки слайдера',
                'verbose_name_plural': 'Настройки слайдера',
            },
        ),
    ]
