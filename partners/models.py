import logging

from django.db import models

logger = logging.getLogger(__name__)


class Partner(models.Model):
    """
    Компания-партнёр (блок «Наши партнёры» на главной странице).
    Логотип хранится как изображение, сайт — как ссылка.
    """
    name = models.CharField(max_length=150, unique=True, verbose_name='Название компании')
    logo = models.ImageField(
        upload_to='partners/', blank=True, null=True, verbose_name='Логотип'
    )
    website = models.URLField(verbose_name='Сайт компании')
    description = models.CharField(max_length=255, blank=True, verbose_name='Описание')
    order = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Порядок отображения',
        help_text='Меньшее число — выше в списке',
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Показывать на сайте',
    )

    class Meta:
        verbose_name = 'Партнёр'
        verbose_name_plural = 'Партнёры'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        logger.info('Partner сохранён: %s', self.name)
        super().save(*args, **kwargs)
