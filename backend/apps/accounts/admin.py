from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class HakimiUserAdmin(UserAdmin):
    list_display=("username","email","role","can_publish_articles","is_active","is_suspended","is_staff")
    list_filter=("role","is_suspended","is_active","is_staff")
    fieldsets=UserAdmin.fieldsets+(("BargDanesh Library",{"fields":("role","is_suspended","can_publish_articles")}),)
