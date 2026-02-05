from django.urls import path
from .views import CSVUploadView, HistoryView, PDFReportView, CSVExportView

urlpatterns = [
    path('upload/', CSVUploadView.as_view(), name='csv-upload'),
    path('history/', HistoryView.as_view(), name='history'),
    path('report/<int:pk>/', PDFReportView.as_view(), name='pdf-report'),
    path('export-csv/<int:pk>/', CSVExportView.as_view(), name='export-csv'),
]
