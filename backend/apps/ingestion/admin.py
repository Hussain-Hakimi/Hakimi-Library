from django.contrib import admin
from .models import BookFile, BulkImport, BulkImportItem
admin.site.register(BookFile)
admin.site.register(BulkImport)
admin.site.register(BulkImportItem)
