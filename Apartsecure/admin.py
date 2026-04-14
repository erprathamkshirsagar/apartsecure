from django.contrib import admin
from .models import Signup

@admin.register(Signup)
class SignupAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'first_name',
        'surname',
        'email',
        'mobile',
        'role',
        'created_at',
    )

    search_fields = ('email', 'mobile', 'first_name', 'surname')
    list_filter = ('role', 'gender', 'created_at')
    ordering = ('-created_at',)
