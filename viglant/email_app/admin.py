from django.contrib import admin
from .models import EmailLog, BulkEmailJob

@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'subject', 'sent_at', 'status')
    list_filter = ('status', 'sent_at')
    search_fields = ('recipient', 'subject')
    readonly_fields = ('sent_at',)

@admin.register(BulkEmailJob)
class BulkEmailJobAdmin(admin.ModelAdmin):
    list_display = ('subject', 'total_emails', 'successful_emails', 'failed_emails', 'created_at', 'status')
    list_filter = ('status', 'created_at')
    readonly_fields = ('created_at', 'total_emails', 'successful_emails', 'failed_emails')