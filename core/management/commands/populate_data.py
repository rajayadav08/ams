from django.core.management.base import BaseCommand
from core.models import User, Course, Enrollment, Attendance, Assessment, StudentProfile
import random

class Command(BaseCommand):
    help = "Populate database with 5 students, 5 faculty, courses, enrollments, attendance, and assessments"

    def handle(self, *args, **kwargs):
        # Define lists of meaningful names and data
        faculty_names = ['Faculty1', 'Faculty2', 'Faculty3', 'Faculty4', 'Faculty5']
        student_names = ['Student1', 'Student2', 'Student3', 'Student4', 'Student5']
        course_names = ['MCA', 'BCA', 'B.Tech']
        assessment_titles = ['C Programming', 'Data Structures', 'Algorithm Design', 'Database Management', 'Operating Systems']

        # Create Faculty Members (5)
        faculty_list = []
        for name in faculty_names:
            faculty = User.objects.create_user(
                username=name,
                email=f'{name.lower()}@example.com',
                password='password123',
                role='faculty',
                phone=f'123456789{name[-1]}',
                address=f'{name} Address',
            )
            faculty_list.append(faculty)

        self.stdout.write(self.style.SUCCESS(f"Created {len(faculty_list)} faculty members."))

        # Create Students (5)
        student_list = []
        for idx, name in enumerate(student_names):
            student = User.objects.create_user(
                username=name,
                email=f'{name.lower()}@example.com',
                password='password123',
                role='student',
                phone=f'987654321{name[-1]}',
                address=f'{name} Address',
            )
            # Manually create the StudentProfile with enrollment_number using idx
            student_profile, created = StudentProfile.objects.get_or_create(
                user=student,
                defaults={
                    'enrollment_number': f'EN{1000 + idx}',
                    'current_semester': random.randint(1, 8),
                    'program': 'MCA',
                    'cgpa': random.uniform(0.0, 4.0)
                }
            )
            student_list.append(student)

        self.stdout.write(self.style.SUCCESS(f"Created {len(student_list)} students."))

        # Create Courses (3)
        course_list = []
        for course_name in course_names:
            course = Course.objects.create(
                code=f'{course_name[:3].upper()}-001',
                name=course_name,
                description=f'{course_name} course description',
                credits=random.randint(3, 5),
                faculty=random.choice(faculty_list)
            )
            course_list.append(course)

        self.stdout.write(self.style.SUCCESS(f"Created {len(course_list)} courses."))

        # Enroll Students in Courses (Each student in 2 courses)
        for student in student_list:
            for course in random.sample(course_list, 2):  # Enroll in 2 random courses
                Enrollment.objects.create(
                    student=student,
                    course=course,
                    semester=random.randint(1, 8),
                    year=2025,
                    final_grade=random.choice(['A', 'B', 'C', 'D', 'F'])
                )

        self.stdout.write(self.style.SUCCESS(f"Enrolled students in courses."))

        # Create Attendance (Random attendance for each student)
        for enrollment in Enrollment.objects.all():
            for _ in range(5):  # 5 attendance records per student
                attendance_date = f'2025-01-{random.randint(1, 31):02d}'

                # Check if attendance already exists for this enrollment and date
                if not Attendance.objects.filter(enrollment=enrollment, date=attendance_date).exists():
                    Attendance.objects.create(
                        enrollment=enrollment,
                        date=attendance_date,
                        status=random.choice([True, False])  # True for Present, False for Absent
                    )

        self.stdout.write(self.style.SUCCESS(f"Created attendance records for students."))

        # Create Assessments (Random assessments for each student)
        for enrollment in Enrollment.objects.all():
            for title in assessment_titles:  # Assign each assessment title
                Assessment.objects.create(
                    enrollment=enrollment,
                    title=title,
                    max_marks=random.randint(50, 100),
                    obtained_marks=random.randint(30, 100),
                    date=f'2025-02-{random.randint(1, 28):02d}',
                    weight=random.uniform(10.0, 50.0)
                )

        self.stdout.write(self.style.SUCCESS(f"Created assessments for students."))

        self.stdout.write(self.style.SUCCESS("Successfully populated the database with sample data."))
