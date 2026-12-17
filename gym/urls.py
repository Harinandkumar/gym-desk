from django.urls import path
from . import views

urlpatterns = [path('', views.dashboard, name='dashboard')]
urlpatterns += [
    path('members/', views.members, name='members'),
    path('members/add/', views.member_edit, name='member_add'),
    path('members/<int:pk>/', views.member_detail, name='member'),
    path('members/<int:pk>/edit/', views.member_edit, name='member_edit'),
]
urlpatterns += [path('members/<int:pk>/membership/add/', views.membership_add, name='membership_add')]
urlpatterns += [
    path('memberships/<int:pk>/payment/add/', views.payment_add, name='payment_add'),
    path('receipts/<uuid:token>/', views.payment_receipt, name='receipt'),
    path('receipts/<uuid:token>/void/', views.payment_void, name='payment_void'),
]
urlpatterns += [path('reminders/dismiss/', views.dismiss_notification, name='dismiss_notification')]
urlpatterns += [path('reports/', views.reports, name='reports'), path('reports/<slug:kind>/', views.reports, name='report')]
urlpatterns += [path('manifest.webmanifest', views.manifest, name='manifest'), path('gym-worker.js', views.service_worker, name='service_worker')]
urlpatterns += [path('workspace/', views.switch_workspace, name='switch_workspace')]
