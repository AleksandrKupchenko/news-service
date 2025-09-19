from django.contrib import admin
from .models import User, ActivationCode


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "username", "first_name", "last_name", "is_active", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")


@admin.register(ActivationCode)
class ActivationCodeAdmin(admin.ModelAdmin):
    list_display = ("user", "code", "created_at", "expired_at")
    search_fields = ("user__email", "code")
