"""Reports models."""
from django.db import models
from mcms.apps.core.models import BaseModel

class Report(BaseModel):
    title = models.CharField(max_length=255)
    report_type = models.CharField(max_length=50)
    class Meta:
        ordering = ['-created_at']
