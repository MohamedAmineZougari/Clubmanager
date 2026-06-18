from django.urls import path
from clubs import views

urlpatterns = [
    # Dashboards
    path('dashboard/',           views.dashboard_router,              name='dashboard'),
    path('dashboard/admin/',     views.AdminDashboardView.as_view(),  name='admin_dashboard'),
    path('dashboard/club-admin/',views.ClubAdminDashboardView.as_view(),name='clubadmin_dashboard'),
    path('dashboard/manager/',   views.ManagerDashboardView.as_view(),name='manager_dashboard'),
    path('dashboard/member/',    views.MemberDashboardView.as_view(), name='member_dashboard'),
    # Pages
    path('',                     views.home_view,                     name='home'),
    path('clubs/',               views.clubs_list,                    name='clubs_list'),
    path('clubs/create/',        views.ClubCreateView.as_view(),      name='club_create'),
    path('clubs/<int:pk>/',      views.club_detail,                   name='club_detail'),
    path('clubs/<int:pk>/edit/', views.ClubEditView.as_view(),        name='club_edit'),
    path('clubs/<int:pk>/delete/',views.ClubDeleteView.as_view(),     name='club_delete'),
    path('clubs/<int:pk>/assign-admin/', views.AssignClubAdminView.as_view(), name='assign_admin'),
    path('clubs/<int:pk>/join/', views.JoinClubView.as_view(),        name='join_club'),
    path('clubs/<int:pk>/request-promotion/', views.RequestPromotionView.as_view(), name='request_promotion'),
    # Membership approvals
    path('memberships/<int:pk>/approve/', views.ApproveMembershipView.as_view(), name='approve_membership'),
    path('memberships/<int:pk>/reject/',  views.RejectMembershipView.as_view(),  name='reject_membership'),
    # Event workflows
    path('clubs/<int:club_pk>/events/propose/', views.ProposeEventView.as_view(),  name='propose_event'),
    path('clubs/<int:club_pk>/members/propose/',views.ProposeMemberView.as_view(), name='propose_member'),
    path('events/<int:pk>/approve/', views.ApproveEventView.as_view(), name='approve_event'),
    path('events/<int:pk>/reject/',  views.RejectEventView.as_view(),  name='reject_event'),
    # Lists
    path('evenements/',          views.events_list,                   name='events_list'),
    path('membres/',             views.members_list,                  name='members_list'),
]
