from django.urls import include, path
from django.contrib.auth.views import LogoutView
from .views_public import signup, role_dashboard

class CustomLogoutView(LogoutView):
    http_method_names = ['get', 'post', 'options']
    next_page = '/'

    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)

app_name = 'accounts'

urlpatterns = [
    path('profile/', role_dashboard, name='profile'),
    path('dashboard/', role_dashboard, name='dashboard'),
    path('signup/', signup, name='signup'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('', include('django.contrib.auth.urls')),
]
