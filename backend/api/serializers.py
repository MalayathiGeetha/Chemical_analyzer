from rest_framework import serializers
from .models import UploadedDataset

class UploadedDatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedDataset
        fields = ['id', 'filename', 'upload_date', 'summary', 'data']
        read_only_fields = ['upload_date']
