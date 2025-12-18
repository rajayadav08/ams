# core/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from .models import *
from .ml_models.predictive_analytics import predict_student_performance
import pandas as pd
from .forms import UserRegistrationForm
from .models import  Course, Enrollment,Assessment
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
from django.http import HttpResponse
import joblib
from django.contrib import messages
from datetime import datetime
from .forms import UserProfileForm, StudentProfileDisplayForm
from django.contrib.auth import login
import random
import string
from .forms import AssessmentForm
def is_admin(user):
    return user.is_authenticated and user.role == 'admin'

class DashboardView(LoginRequiredMixin, ListView):
    template_name = 'core/dashboard.html'
    context_object_name = 'courses'

    def get_queryset(self):
        if self.request.user.role == 'student':
            return Course.objects.filter(
                enrollment__student=self.request.user
            ).distinct()
        elif self.request.user.role == 'faculty':
            return Course.objects.filter(faculty=self.request.user)
        return Course.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.role == 'student':
            context['attendance'] = Attendance.objects.filter(
                enrollment__student=user
            ).order_by('-date')[:5]
            context['attended_count'] = Attendance.objects.filter(
                enrollment__student=user, status=True
            ).count()

           
            attended_count = Attendance.objects.filter(status=True, enrollment__student=user).count()
            total_attendance = Attendance.objects.filter(enrollment__student=user).count()
            context['total_attendance'] = total_attendance
            attendance_percentage = (attended_count / total_attendance * 100) if total_attendance else 0  # Prevents division by zero

            context['attendance_percentage'] = attendance_percentage
            
            context['assessments'] = Assessment.objects.filter(
                enrollment__student=user
            ).order_by('-date')[:5]
            
            context['alerts'] = Alert.objects.filter(
                student=user, is_read=False
            ).order_by('-created_at')
            
            # Fetch all enrollments
            enrollments = Enrollment.objects.filter(student=user)
            context['enrollments'] = enrollments
            

            # Attendance Data (converted to string keys)
            attendance_data = {
                str(enrollment.course.id): {
                    'total_attendance': Attendance.objects.filter(enrollment=enrollment).count(),
                    'attendance_percentage': (
                        (Attendance.objects.filter(enrollment=enrollment, status=True).count() /
                        Attendance.objects.filter(enrollment=enrollment).count()) * 100
                        if Attendance.objects.filter(enrollment=enrollment).count() > 0 else 0
                    )
                }
                for enrollment in enrollments
            }

           

            model = joblib.load("risk_model.pkl")
            grades = {}
            grades_risks = {}
            for enrollment in enrollments:
                assessments = Assessment.objects.filter(enrollment=enrollment)
                total_weighted_score = 0
                total_weight = 0

                for assessment in assessments:
                    if assessment.obtained_marks is not None:
                        weighted_score = assessment.obtained_marks * (assessment.weight / 100)
                        total_weighted_score += weighted_score
                        total_weight += (assessment.weight / 100)

                if total_weight > 0:
                    avg_grade = total_weighted_score / total_weight
                else:
                    avg_grade = None

                attendance = Attendance.objects.filter(enrollment=enrollment,status=True).count()
                total_days = Attendance.objects.filter(enrollment=enrollment).count()
                attendance_percentage = (attendance / total_days) * 100 if total_days > 0 else 0
                avg_marks = (
                    sum(a.obtained_marks if a.obtained_marks is not None else 0 for a in assessments)
                    / sum(a.max_marks for a in assessments) * 100
                    if assessments else 0
                )

                risk_prediction = model.predict([[attendance_percentage, avg_marks]])[0]
                grades[str(enrollment.course.id)] = avg_grade
                grades_risks[str(enrollment.course.id)] = int(risk_prediction)

            context['grades'] = grades
            context['grades_risks'] = grades_risks
            
        

            context['attendance_data'] = attendance_data
            

        elif user.role == 'faculty':
            context['courses'] = Course.objects.filter(faculty=user)
            context['total_students'] = Enrollment.objects.filter(course__faculty=user).values('student').distinct().count()
            # Get all student enrollments for this faculty's courses
            faculty_enrollments = Enrollment.objects.filter(course__faculty=user)
            context['faculty_enrollments'] = faculty_enrollments
            # Prepare attendance data for students
            faculty_attendance_data = {}
            for enrollment in faculty_enrollments:
                total_attendance = Attendance.objects.filter(enrollment=enrollment).count()
                attended = Attendance.objects.filter(enrollment=enrollment, status=True).count()
                faculty_attendance_data[str(enrollment.id)] = {
                    'total_attendance': total_attendance,
                    'attendance_percentage': (attended / total_attendance * 100) if total_attendance > 0 else 0
                }
            context['faculty_attendance_data'] = faculty_attendance_data

            # Calculate average grades for students
            faculty_grades = {}
            for enrollment in faculty_enrollments:
                assessments = enrollment.assessments.all()
                if assessments.exists():
                    avg_grade = sum(a.obtained_marks or 0 for a in assessments) / sum(a.max_marks for a in assessments) * 100
                    faculty_grades[str(enrollment.id)] = avg_grade
                else:
                    faculty_grades[str(enrollment.id)] = None
            context['faculty_grades'] = faculty_grades

        return context






@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    # Get the student's enrollment in this course
    enrollment = Enrollment.objects.filter(course=course, student=request.user).first()

    # Get assessments only if the student is enrolled in the course
    assessments = Assessment.objects.filter(enrollment=enrollment) if enrollment else None

    return render(request, 'core/course_detail.html', {
        'course': course,
        'assessments': assessments,
        'is_enrolled': enrollment is not None
    })


def assessment_detail(request, assessment_id):
    assessment = get_object_or_404(Assessment, id=assessment_id)
    return render(request, 'core/assessment_detail.html', {'assessment': assessment})



@login_required
def enroll_course(request):
    student = request.user
    available_courses = Course.objects.all()
    
    if request.method == "POST":
        course_id = request.POST.get("course")
        semester = request.POST.get("semester")
        year = request.POST.get("year")
        course = Course.objects.get(id=course_id)
        
        # Check if already enrolled
        if Enrollment.objects.filter(student=student, course=course).exists():
            messages.error(request, "You are already enrolled in this course.", extra_tags='alert-danger')
        else:
            # Check if prerequisites are met
            unmet_prerequisites = course.prerequisites.exclude(
                id__in=Enrollment.objects.filter(student=student).values_list("course", flat=True)
            )
            
            if unmet_prerequisites.exists():
                messages.error(request, "You must complete all prerequisites before enrolling in this course.", extra_tags='alert-warning')
            else:
                Enrollment.objects.create(student=student, course=course, semester=semester, year=year)
                messages.success(request, "Successfully enrolled in the course.", extra_tags='alert-success')
                return redirect("enroll_course")
    
    return render(request, "core/enroll_course.html", {"courses": available_courses})


@login_required
def view_attendance(request):
    student = request.user
    enrollments = Enrollment.objects.filter(student=student)
    selected_course = request.GET.get("course")
    
    if selected_course:
        enrollments = enrollments.filter(course_id=selected_course)
    
    attendance_records = Attendance.objects.filter(enrollment__in=enrollments)
    
    return render(request, "core/attendance.html", {"enrollments": enrollments, "attendance_records": attendance_records})


@login_required
def export_attendance_pdf(request):
    student = request.user
    enrollments = Enrollment.objects.filter(student=student)
    attendance_records = Attendance.objects.filter(enrollment__in=enrollments)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="attendance.pdf"'
    
    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter
    p.drawString(100, height - 50, f"Attendance Report - {student.first_name} {student.last_name}({datetime.today()})")
    
    data = [["Course", "Date", "Status"]]
    for record in attendance_records:
        data.append([record.enrollment.course.name, record.date.strftime('%Y-%m-%d'), "Present" if record.status else "Absent"])
    
    table = Table(data, colWidths=[200, 100, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    table.wrapOn(p, width, height)
    table.drawOn(p, 50, height - 100 - (len(attendance_records) * 20))
    
    p.showPage()
    p.save()
    return response


@login_required
def view_assessments(request):
    student = request.user
    enrollments = Enrollment.objects.filter(student=student)
    selected_course = request.GET.get("course")
    
    if selected_course:
        enrollments = enrollments.filter(course_id=selected_course)
    
    assessments = Assessment.objects.filter(enrollment__in=enrollments)
    
    return render(request, "core/assessments.html", {"enrollments": enrollments, "assessments": assessments})

@login_required
def export_assessments_pdf(request):
    student = request.user
    enrollments = Enrollment.objects.filter(student=student)
    assessments = Assessment.objects.filter(enrollment__in=enrollments)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="assessments.pdf"'
    
    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter
    p.drawString(100, height - 50, f"Assessment Report - {student.first_name} {student.last_name} ({datetime.today()})")
    
    data = [["Course", "Title", "Max Marks", "Obtained Marks", "Date"]]
    for assessment in assessments:
        data.append([
            assessment.enrollment.course.name, 
            assessment.title, 
            assessment.max_marks, 
            assessment.obtained_marks if assessment.obtained_marks is not None else "N/A", 
            assessment.date.strftime('%Y-%m-%d')
        ])
    
    table = Table(data, colWidths=[150, 150, 80, 80, 80, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    table.wrapOn(p, width, height)
    table.drawOn(p, 50, height - 100 - (len(assessments) * 20))
    
    p.showPage()
    p.save()
    return response

@login_required
def profile(request):
    # Get the user-related information
    user_form = UserProfileForm(instance=request.user)
    student_form = None
    if request.user.role == 'student':
        # Get the student profile (student-specific information)
        student_profile = StudentProfile.objects.get(user=request.user)
        student_form = StudentProfileDisplayForm(instance=student_profile)

    return render(request, 'core/profile.html', {
        'user_form': user_form,
        'student_form': student_form,  # Display student-specific fields as read-only
    })

def generate_enrollment_number():
    """Generate a random enrollment number."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            
            # If the user is a student, create the student profile
            if 'student' in form.cleaned_data.get('role').lower():
                program = form.cleaned_data.get('program')
                enrollment_number = generate_enrollment_number()
                student_profile = StudentProfile(
                    user=user,
                    enrollment_number=enrollment_number,
                    current_semester=1,  # Set semester to 1
                    program=program,  # Set program to None
                    cgpa=0.0,  # Set CGPA to 0
                )
                student_profile.save()
           
            

            
            return redirect('login')  # Redirect to login or another page after successful registration
    else:
        form = UserRegistrationForm()
    
    return render(request, 'registration/register.html', {'form': form})


@login_required
def add_assessment(request):
    if request.method == 'POST':
        form = AssessmentForm(request.POST, faculty=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Assessment added successfully.')
            return redirect('/') 
    else:
        form = AssessmentForm(faculty=request.user)
    
    return render(request, 'core/add_assessment.html', {'form': form})

@login_required
def view_assessment_faculty(request):
    if request.user.role != 'faculty':
        return redirect('/')

    faculty = request.user
    selected_course = request.GET.get("course")

    enrollments = Enrollment.objects.filter(course__faculty=faculty)
    if selected_course:
        enrollments = enrollments.filter(course_id=selected_course)

    assessments = Assessment.objects.filter(enrollment__in=enrollments).select_related("enrollment__student")

    return render(request, "core/assessments.html", {"enrollments": enrollments, "assessments": assessments})