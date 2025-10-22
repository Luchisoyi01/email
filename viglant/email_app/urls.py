from django.urls import path
from . import views

urlpatterns = [
    path('', views.send_email_view, name='send_email'),
    path('bulk/', views.bulk_email_view, name='bulk_email'),    
    #path('bulk-progress/<int:job_id>/', views.bulk_email_progress_view, name='bulk_email_progress'),
    path('bulk-debug/', views.bulk_email_debug_view, name='bulk_email_debug'),
    path('download-template/', views.download_excel_template, name='download_template'),
    path('logs/', views.email_logs_view, name='email_logs'),
]