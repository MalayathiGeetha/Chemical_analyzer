import pandas as pd
from rest_framework import status, views
from rest_framework.response import Response
from .models import UploadedDataset
from .serializers import UploadedDatasetSerializer
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import json

class CSVUploadView(views.APIView):
    def post(self, request, format=None):
        if 'file' not in request.FILES:
            return Response({"error": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST)
        
        file = request.FILES['file']
        if not file.name.endswith('.csv'):
            return Response({"error": "File must be a CSV"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            df = pd.read_csv(file)
            # Required columns: Equipment Name, Type, Flowrate, Pressure, Temperature
            required_columns = ['Equipment Name', 'Type', 'Flowrate', 'Pressure', 'Temperature']
            if not all(col in df.columns for col in required_columns):
                return Response({"error": f"CSV missing required columns: {required_columns}"}, status=status.HTTP_400_BAD_REQUEST)

            # Analytics
            summary = {
                "total_count": len(df),
                "averages": {
                    "Flowrate": df['Flowrate'].mean(),
                    "Pressure": df['Pressure'].mean(),
                    "Temperature": df['Temperature'].mean(),
                },
                "type_distribution": df['Type'].value_counts().to_dict(),
            }

            # Advanced Analytics: Anomalies (Z-score > 2)
            for col in ['Pressure', 'Temperature']:
                mean = df[col].mean()
                std = df[col].std()
                if std > 0:
                    df[f'{col}_status'] = df[col].apply(
                        lambda x: 'Critical' if abs(x - mean) > 2 * std else 'Normal'
                    )
                else:
                    df[f'{col}_status'] = 'Normal'

            summary['anomalies_count'] = len(df[
                (df['Pressure_status'] == 'Critical') | (df['Temperature_status'] == 'Critical')
            ])
            
            # Correlation data (Pressure vs Temperature)
            summary['correlation_data'] = [
                {'x': row['Pressure'], 'y': row['Temperature'], 'name': row['Equipment Name']}
                for _, row in df.iterrows()
            ]

            # Save to DB
            dataset = UploadedDataset.objects.create(
                filename=file.name,
                summary=summary,
                data=df.to_dict(orient='records')
            )

            # Keep only last 5
            ids_to_keep = UploadedDataset.objects.order_by('-upload_date').values_list('id', flat=True)[:5]
            UploadedDataset.objects.exclude(id__in=ids_to_keep).delete()

            return Response({
                "message": "File uploaded and processed successfully",
                "id": dataset.id,
                "summary": summary,
                "data": dataset.data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class HistoryView(views.APIView):
    def get(self, request):
        datasets = UploadedDataset.objects.all()[:5]
        serializer = UploadedDatasetSerializer(datasets, many=True)
        return Response(serializer.data)

class PDFReportView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = UploadedDataset.objects.get(pk=pk)
            summary = dataset.summary
            
            buffer = io.BytesIO()
            p = canvas.Canvas(buffer, pagesize=letter)
            width, height = letter
            
            p.drawString(100, height - 50, f"Chemical Equipment Parameter Report: {dataset.filename}")
            p.drawString(100, height - 70, f"Date: {dataset.upload_date}")
            
            p.drawString(100, height - 100, "Summary Statistics:")
            p.drawString(120, height - 120, f"Total Equipment Count: {summary['total_count']}")
            
            y = height - 140
            p.drawString(120, y, "Averages:")
            y -= 20
            for key, val in summary['averages'].items():
                p.drawString(140, y, f"{key}: {val:.2f}")
                y -= 20
            
            y -= 10
            p.drawString(120, y, "Equipment Type Distribution:")
            y -= 20
            for equip_type, count in summary['type_distribution'].items():
                p.drawString(140, y, f"{equip_type}: {count}")
                y -= 20
                
            p.showPage()
            p.save()
            
            buffer.seek(0)
            return HttpResponse(buffer, content_type='application/pdf')
        except UploadedDataset.DoesNotExist:
            return Response({"error": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)

class CSVExportView(views.APIView):
    def get(self, request, pk):
        try:
            dataset = UploadedDataset.objects.get(pk=pk)
            df = pd.DataFrame(dataset.data)
            
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{dataset.filename}"'
            df.to_csv(path_or_buf=response, index=False)
            return response
        except UploadedDataset.DoesNotExist:
            return Response({"error": "Dataset not found"}, status=status.HTTP_404_NOT_FOUND)
