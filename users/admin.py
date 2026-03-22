from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "first_name", "last_name", "profile_type", "is_active"]
    list_filter = ["profile_type", "is_active"]
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Profile", {"fields": ("profile_type",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Profile", {"fields": ("profile_type",)}),
    )
