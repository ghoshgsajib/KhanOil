from django.urls import path
from django.contrib.auth.views import LogoutView
from .views_public import (
    home, 
    signup_role_select, 
    signup_dealer, 
    signup_seller, 
    signup_success,
    login_view, 
    logout_view,
    get_districts,
    get_areas
)

app_name = 'accounts'

urlpatterns = [
    # Home
    path('', home, name='home'),
    
    # Authentication
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    
    # Signup flow
    path('signup/', signup_role_select, name='signup'),
    path('signup/dealer/', signup_dealer, name='signup_dealer'),
    path('signup/seller/', signup_seller, name='signup_seller'),
    path('signup/success/', signup_success, name='signup_success'),
    
    # AJAX endpoints for location selection
    path('api/districts/<int:division_id>/', get_districts, name='get_districts'),
    path('api/areas/<int:district_id>/', get_areas, name='get_areas'),
]
