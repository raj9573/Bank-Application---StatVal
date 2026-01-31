import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bankapplication.settings")

app = Celery("bankapplication")

app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
