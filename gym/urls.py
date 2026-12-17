from django.urls import path
from . import views

urlpatterns = [path('', views.dashboard, name='dashboard')]
urlpatterns += [
    path('members/', views.members, name='members'),
    path('members/add/', views.member_edit, name='member_add'),
    path('members/<int:pk>/', views.member_detail, name='member'),
    path('members/<int:pk>/edit/', views.member_edit, name='member_edit'),
]
