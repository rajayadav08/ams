from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db.utils import IntegrityError
from django.utils import timezone
from .models import User, Course, StudentProfile, Enrollment, Attendance, Assessment, Alert
from django.core.files.uploadedfile import SimpleUploadedFile

class UserModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username='testuser',
            email='test@example.com',
            role='student',
            phone='1234567890',
            address='Test Address'
        )

    def test_user_creation(self):
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.role, 'student')
        self.assertEqual(self.user.phone, '1234567890')
        self.assertEqual(self.user.address, 'Test Address')

    def test_invalid_role(self):
        with self.assertRaises(ValidationError):
            user = User(
                username='invalid',
                role='invalid_role'
            )
            user.full_clean()

class CourseModelTest(TestCase):
    def setUp(self):
        self.faculty = User.objects.create(
            username='faculty',
            role='faculty'
        )
        self.course = Course.objects.create(
            code='CS101',
            name='Introduction to Programming',
            description='Basic programming concepts',
            credits=3,
            faculty=self.faculty
        )

    def test_course_creation(self):
        self.assertEqual(self.course.code, 'CS101')
        self.assertEqual(self.course.name, 'Introduction to Programming')
        self.assertEqual(self.course.credits, 3)
        self.assertEqual(self.course.faculty, self.faculty)

    def test_unique_code(self):
        with self.assertRaises(IntegrityError):
            Course.objects.create(
                code='CS101',
                name='Another Course',
                description='Description',
                credits=3
            )

    def test_prerequisites(self):
        prereq_course = Course.objects.create(
            code='CS100',
            name='Computer Basics',
            description='Basic computer concepts',
            credits=3
        )
        self.course.prerequisites.add(prereq_course)
        self.assertIn(prereq_course, self.course.prerequisites.all())

class StudentProfileModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username='student',
            role='student'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            enrollment_number='EN123456',
            current_semester=1,
            program='Computer Science',
            cgpa=3.5
        )

    def test_profile_creation(self):
        self.assertEqual(self.profile.enrollment_number, 'EN123456')
        self.assertEqual(self.profile.current_semester, 1)
        self.assertEqual(self.profile.program, 'Computer Science')
        self.assertEqual(self.profile.cgpa, 3.5)

    def test_invalid_cgpa(self):
        with self.assertRaises(ValidationError):
            profile = StudentProfile(
                user=self.user,
                enrollment_number='EN123457',
                current_semester=1,
                program='Computer Science',
                cgpa=5.0
            )
            profile.full_clean()

class EnrollmentModelTest(TestCase):
    def setUp(self):
        self.student = User.objects.create(username='student', role='student')
        self.faculty = User.objects.create(username='faculty', role='faculty')
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3,
            faculty=self.faculty
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )

    def test_enrollment_creation(self):
        self.assertEqual(self.enrollment.student, self.student)
        self.assertEqual(self.enrollment.course, self.course)
        self.assertEqual(self.enrollment.semester, 1)
        self.assertEqual(self.enrollment.year, 2023)

    def test_unique_enrollment(self):
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(
                student=self.student,
                course=self.course,
                semester=1,
                year=2023
            )

class AttendanceModelTest(TestCase):
    def setUp(self):
        self.student = User.objects.create(username='student', role='student')
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )
        self.attendance = Attendance.objects.create(
            enrollment=self.enrollment,
            date=timezone.now().date(),
            status=True
        )

    def test_attendance_creation(self):
        self.assertEqual(self.attendance.enrollment, self.enrollment)
        self.assertTrue(self.attendance.status)

    def test_unique_attendance_date(self):
        with self.assertRaises(IntegrityError):
            Attendance.objects.create(
                enrollment=self.enrollment,
                date=self.attendance.date,
                status=False
            )

class AssessmentModelTest(TestCase):
    def setUp(self):
        self.student = User.objects.create(username='student', role='student')
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )
        self.assessment = Assessment.objects.create(
            enrollment=self.enrollment,
            title='Midterm',
            max_marks=100.0,
            obtained_marks=85.5,
            date=timezone.now().date(),
            weight=30.0
        )

    def test_assessment_creation(self):
        self.assertEqual(self.assessment.title, 'Midterm')
        self.assertEqual(self.assessment.max_marks, 100.0)
        self.assertEqual(self.assessment.obtained_marks, 85.5)
        self.assertEqual(self.assessment.weight, 30.0)

    def test_invalid_weight(self):
        with self.assertRaises(ValidationError):
            assessment = Assessment(
                enrollment=self.enrollment,
                title='Invalid Weight',
                max_marks=100.0,
                weight=101.0,
                date=timezone.now().date()
            )
            assessment.full_clean()

class AlertModelTest(TestCase):
    def setUp(self):
        self.student = User.objects.create(username='student', role='student')
        self.alert = Alert.objects.create(
            student=self.student,
            type='attendance',
            message='Low attendance warning'
        )

    def test_alert_creation(self):
        self.assertEqual(self.alert.type, 'attendance')
        self.assertEqual(self.alert.message, 'Low attendance warning')
        self.assertFalse(self.alert.is_read)
        self.assertIsNotNone(self.alert.created_at)

    def test_invalid_alert_type(self):
        with self.assertRaises(ValidationError):
            alert = Alert(
                student=self.student,
                type='invalid_type',
                message='Test message'
            )
            alert.full_clean()


from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime
from .models import Course, Enrollment, Assessment, Attendance, StudentProfile, Alert
from django.core.files.uploadedfile import SimpleUploadedFile
from .forms import UserRegistrationForm, AssessmentForm

User = get_user_model()

class DashboardViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        # Create test users
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.faculty = User.objects.create_user(
            username='faculty',
            password='testpass123',
            role='faculty'
        )
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            role='admin'
        )
        
        # Create test course
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3,
            faculty=self.faculty
        )
        
        # Create enrollment
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )

    def test_dashboard_student_view(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/dashboard.html')
        self.assertIn('courses', response.context)
        self.assertIn('attendance', response.context)
        self.assertIn('assessments', response.context)

    def test_dashboard_faculty_view(self):
        self.client.login(username='faculty', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/dashboard.html')
        self.assertIn('courses', response.context)
        self.assertIn('total_students', response.context)

    

class CourseDetailViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3
        )

    def test_course_detail_view(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('course_detail', args=[self.course.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/course_detail.html')
        self.assertIn('course', response.context)

    def test_course_detail_not_found(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('course_detail', args=[999]))
        self.assertEqual(response.status_code, 404)

class EnrollCourseViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3
        )

    def test_enroll_course_view_get(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('enroll_course'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/enroll_course.html')

    def test_enroll_course_post_success(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.post(reverse('enroll_course'), {
            'course': self.course.id,
            'semester': 1,
            'year': 2023
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Enrollment.objects.filter(
            student=self.student,
            course=self.course
        ).exists())

class AttendanceViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )
        self.attendance = Attendance.objects.create(
            enrollment=self.enrollment,
            date=timezone.now().date(),
            status=True
        )

    def test_view_attendance(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('view_attendance'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/attendance.html')
        self.assertIn('attendance_records', response.context)

    def test_export_attendance_pdf(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('export_attendance_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

class AssessmentViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.faculty = User.objects.create_user(
            username='faculty',
            password='testpass123',
            role='faculty'
        )
        self.course = Course.objects.create(
            code='CS101',
            name='Test Course',
            description='Test Description',
            credits=3,
            faculty=self.faculty
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            semester=1,
            year=2023
        )
        self.assessment = Assessment.objects.create(
            enrollment=self.enrollment,
            title='Test Assessment',
            max_marks=100,
            obtained_marks=85,
            date=timezone.now().date(),
            weight=30
        )

    

    def test_view_assessment_faculty(self):
        self.client.login(username='faculty', password='testpass123')
        response = self.client.get(reverse('view_assessment_faculty'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/assessments.html')

    def test_add_assessment_faculty(self):
        self.client.login(username='faculty', password='testpass123')
        response = self.client.get(reverse('add_assessment'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/add_assessment.html')

    def test_export_assessments_pdf(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('export_assessments_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

class ProfileViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(
            username='student',
            password='testpass123',
            role='student'
        )
        self.student_profile = StudentProfile.objects.create(
            user=self.student,
            enrollment_number='EN123456',
            current_semester=1,
            program='Computer Science',
            cgpa=3.5
        )

    def test_profile_view(self):
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/profile.html')
        self.assertIn('user_form', response.context)
        self.assertIn('student_form', response.context)

class RegistrationViewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_view_get(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/register.html')

   