from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as Base
from accounts.models import User

@admin.register(User)
class UserAdmin(Base):
    ordering = ['email']
    list_display  = ['email','full_name','role','is_active']
    list_filter   = ['role','is_active']
    search_fields = ['email','first_name','last_name']
    fieldsets = (
        (None, {'fields':('email','password')}),
        ('Infos', {'fields':('first_name','last_name','phone','bio','avatar')}),
        ('Rôle', {'fields':('role','is_active','is_staff','is_superuser')}),
    )
    add_fieldsets = ((None,{'classes':('wide',),'fields':('email','first_name','last_name','password1','password2','role')}),)
