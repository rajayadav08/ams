from django import forms


from .models import Course, Enrollment, Assessment


from django.contrib.auth.forms import UserCreationForm
from .models import User
from .models import StudentProfile


class UserRegistrationForm(UserCreationForm):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('faculty', 'Faculty'),
        ('admin', 'Admin'),
    ]

    role = forms.ChoiceField(choices=ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    profile_picture = forms.ImageField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))
    program = forms.ChoiceField(choices=[
        ('B.Tech', 'B.Tech'),
        ('M.Tech', 'M.Tech'),
        ('MBA', 'MBA'),
        ('BBA', 'BBA'),
        ('PhD', 'PhD'),
        ('MCA', 'MCA'),
    ], required=False)
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'phone', 'address', 'profile_picture']
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        
        if password1 != password2:
            raise forms.ValidationError("Passwords do not match.")
        
        return cleaned_data


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'address', 'role','profile_picture'] 
        widgets = {
            'first_name': forms.TextInput(attrs={'readonly': 'readonly'}),
            'last_name': forms.TextInput(attrs={'readonly': 'readonly'}),
            'email': forms.EmailInput(attrs={'readonly': 'readonly'}),
            'phone': forms.TextInput(attrs={'readonly': 'readonly'}),
            'address': forms.TextInput(attrs={'readonly': 'readonly'}),
            'profile_picture': forms.ClearableFileInput(attrs={'readonly': 'readonly'}),
        }

class StudentProfileDisplayForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['enrollment_number', 'current_semester', 'program', 'cgpa']
        widgets = {
            'enrollment_number': forms.TextInput(attrs={'readonly': 'readonly'}),
            'current_semester': forms.NumberInput(attrs={'readonly': 'readonly'}),
            'program': forms.TextInput(attrs={'readonly': 'readonly'}),
            'cgpa': forms.NumberInput(attrs={'readonly': 'readonly'}),
        }




class AssessmentForm(forms.ModelForm):
    class Meta:
        model = Assessment
        fields = ['enrollment', 'title', 'max_marks', 'obtained_marks', 'date', 'weight']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'enrollment': forms.Select(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'max_marks': forms.NumberInput(attrs={'class': 'form-control'}),
            'obtained_marks': forms.NumberInput(attrs={'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, faculty=None, **kwargs):
        super().__init__(*args, **kwargs)
        if faculty:
            self.fields['enrollment'].queryset = Enrollment.objects.filter(course__faculty=faculty)
