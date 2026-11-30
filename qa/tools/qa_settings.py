"""Настройки для прогонов QA (Postman-реплей, нагрузочное тестирование): отдельная БД, DEBUG выключен.

  QA_DB=/tmp/qa.sqlite3 DJANGO_SETTINGS_MODULE=qa.tools.qa_settings python manage.py migrate
Основные настройки проекта не меняются.
"""
import os

from rentcar.settings import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = ['*']
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3',
                         'NAME': os.environ.get('QA_DB', str(BASE_DIR / 'qa_run.sqlite3')),  # noqa: F405
                         'OPTIONS': {'timeout': 30}}}
LOGGING['root']['handlers'] = ['console']                      # noqa: F405  без записи в файл при нагрузке
for _name in list(LOGGING['loggers']):                         # noqa: F405
    LOGGING['loggers'][_name]['handlers'] = ['console']        # noqa: F405
    LOGGING['loggers'][_name]['level'] = os.environ.get('QA_LOG_LEVEL', 'WARNING')  # noqa: F405
