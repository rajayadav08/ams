# core/models.py

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator

class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('faculty', 'Faculty'),
        ('admin', 'Administrator')
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', null=True, blank=True)

class Course(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField()
    credits = models.IntegerField()
    prerequisites = models.ManyToManyField('self', blank=True, symmetrical=False)
    faculty = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})

    def __str__(self):
        return f"{self.code} - {self.name}"

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    enrollment_number = models.CharField(max_length=20, unique=True)
    current_semester = models.IntegerField(validators=[MinValueValidator(1)])
    program = models.CharField(max_length=50)
    cgpa = models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(4.0)])


class Enrollment(models.Model):
    GRADE_CHOICES = [
        ('A', 'Excellent'),
        ('B', 'Good'),
        ('C', 'Average'),
        ('D', 'Below Average'),
        ('F', 'Fail'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'student'})
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    semester = models.IntegerField()
    year = models.IntegerField()
    final_grade = models.CharField(max_length=2, blank=True, null=True, choices=GRADE_CHOICES)  # Renamed from 'grade' to 'final_grade'
    
    class Meta:
        unique_together = ('student', 'course', 'semester', 'year')

    def __str__(self):
        return f"{self.student.username} - {self.course.code}"

class Attendance(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('enrollment', 'date')


class Assessment(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name='assessments')
    title = models.CharField(max_length=100)
    max_marks = models.FloatField()
    obtained_marks = models.FloatField(null=True, blank=True)
    date = models.DateField()
    weight = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(100.0)])

    def __str__(self):
        return f"{self.enrollment.student.username} - {self.title}"

class Alert(models.Model):
    ALERT_TYPES = (
        ('attendance', 'Attendance Alert'),
        ('performance', 'Performance Alert'),
        ('general', 'General Alert')
    )
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'student'})
    type = models.CharField(max_length=20, choices=ALERT_TYPES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)



    





