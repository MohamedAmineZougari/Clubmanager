from django.urls import path
from accounts import views
urlpatterns = [
    path('login/',    views.LoginView.as_view(),  name='login'),
    path('register/', views.RegisterView.as_view(),name='register'),
    path('logout/',   views.logout_view,           name='logout'),
    path('profile/',  views.profile_view,          name='profile'),
    path('settings/', views.settings_view,         name='settings'),
]
