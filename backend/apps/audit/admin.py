from django.contrib import admin
from .models import AuditLog
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display=("created_at","actor","action","target_type","target_id"); readonly_fields=("created_at",); list_filter=("action","target_type")
