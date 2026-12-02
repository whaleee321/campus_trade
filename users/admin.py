from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['student_id', 'name', 'phone', 'role', 'status', 'is_verified', 'credit_score']
    list_filter = ['role', 'status', 'is_verified']
    search_fields = ['student_id', 'name']
    ordering = ['-date_joined']
    fieldsets = (
        (None, {'fields': ('student_id', 'password')}),
        ('Profile', {'fields': ('name', 'phone', 'college')}),
        ('Verification', {'fields': ('real_name', 'id_card', 'is_verified')}),
        ('Status', {'fields': ('role', 'status', 'credit_score')}),
        ('Security', {'fields': ('login_attempts', 'locked_until')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('student_id', 'name', 'phone', 'password1', 'password2')}),
    )
