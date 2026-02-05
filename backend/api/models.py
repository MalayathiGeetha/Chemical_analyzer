from django.db import models
import json

class UploadedDataset(models.Model):
    filename = models.CharField(max_length=255)
    upload_date = models.DateTimeField(auto_now_add=True)
    summary = models.JSONField()
    data = models.JSONField()

    class Meta:
        ordering = ['-upload_date']

    def __str__(self):
        return f"{self.filename} ({self.upload_date})"
