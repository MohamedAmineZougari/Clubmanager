from django.contrib import admin
from clubs.models import Club, Membership, Event

@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display  = ['name','category','admin','is_active','active_members_count']
    list_filter   = ['category','is_active']
    search_fields = ['name']

@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display  = ['user','club','club_role','status','requested_at']
    list_filter   = ['status','club_role']
    search_fields = ['user__email','club__name']

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display  = ['title','club','status','start_date','proposed_by']
    list_filter   = ['status']
    search_fields = ['title']
