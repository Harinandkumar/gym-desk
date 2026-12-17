from django.contrib.auth.views import LogoutView
from django.urls import include, path

from gym.views import StaffLogin

urlpatterns = [path('login/', StaffLogin.as_view(), name='login'), path('logout/', LogoutView.as_view(), name='logout'), path('', include('gym.urls'))]
