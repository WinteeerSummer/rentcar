"""WSGI-приложение для QA: Django + раздача /static/ (в бою это делает nginx, поэтому в основном wsgi.py её нет)."""
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qa.tools.qa_settings')

from django.contrib.staticfiles.handlers import StaticFilesHandler  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = StaticFilesHandler(get_wsgi_application())
