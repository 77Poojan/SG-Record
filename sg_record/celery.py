from __future__ import absolute_import
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sg_record.settings")
app = Celery("sg_record")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
app.conf.timezone = "UTC"
app.conf.broker_transport_options = {"visibility_timeout": float("inf")}
