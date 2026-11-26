from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('courses/', views.select_courses_view, name='select_courses'),
    path('events/public/new/', views.create_public_event_view, name='create_public_event'),
    path('events/personal/new/', views.create_personal_event_view, name='create_personal_event'),
    path('events/<int:event_id>/edit/', views.edit_event_view, name='edit_event'),
    path('events/<int:event_id>/delete/', views.delete_event_view, name='delete_event'),
    path('events/<int:event_id>/report/', views.report_event_view, name='report_event'),
    path('reports/', views.reports_list_view, name='reports_list'),
    path('reports/<int:report_id>/resolve/', views.resolve_report_view, name='resolve_report'),
]
