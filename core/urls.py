
from django.urls import path
from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('assessment/<int:assessment_id>/', views.assessment_detail, name='assessment_detail'),
    path('enroll/', views.enroll_course, name='enroll_course'),
    path('attendance/', views.view_attendance, name='view_attendance'),
    path('attendance/export/', views.export_attendance_pdf, name='export_attendance_pdf'),
    path('assessments/', views.view_assessments, name='view_assessment'),
    path('assessments/export/', views.export_assessments_pdf, name='export_assessments_pdf'),
    path('profile/', views.profile, name='profile'),
    path('register/', views.register, name='register'),
    path('assessment/add/', views.add_assessment, name='add_assessment'),
     path('view_assessments/', views.view_assessment_faculty, name='view_assessment_faculty'),
   
]