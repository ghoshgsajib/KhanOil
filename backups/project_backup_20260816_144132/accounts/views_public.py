from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from rest_framework.authtoken.models import Token


@login_required
def role_dashboard(request):
    user = request.user
    profile = getattr(user, 'profile', None)
    if profile and profile.role == 'dealer':
        return redirect('dealers:dashboard')
    if profile and profile.role == 'seller':
        return redirect('sellers:dashboard')
    if user.is_staff or (profile and profile.role == 'admin'):
        return redirect('/admin/')
    return render(request, 'accounts/dashboard.html', {'profile': profile})


def signup(request):
    return render(request, 'accounts/signup.html')
