# core/ml_models/predictive_analytics.py

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from ..models import Enrollment, Attendance, Assessment

def prepare_student_data(student_id):
    """Prepare student data for prediction."""
    enrollments = Enrollment.objects.filter(student_id=student_id)
    
    student_data = []
    for enrollment in enrollments:
        # Calculate attendance rate
        attendance = Attendance.objects.filter(enrollment=enrollment)
        attendance_rate = attendance.filter(status=True).count() / attendance.count() if attendance.count() > 0 else 0
        
        # Calculate average assessment performance
        assessments = Assessment.objects.filter(enrollment=enrollment)
        avg_performance = assessments.aggregate(
            avg_score=models.Avg(models.F('obtained_marks') / models.F('max_marks'))
        )['avg_score'] or 0
        
        student_data.append({
            'attendance_rate': attendance_rate,
            'avg_performance': avg_performance,
            'current_semester': enrollment.student.studentprofile.current_semester,
            'previous_cgpa': enrollment.student.studentprofile.cgpa
        })
    
    return pd.DataFrame(student_data)

def train_model():
    """Train the predictive model."""
    # Get historical data
    all_data = []
    for enrollment in Enrollment.objects.all():
        attendance_rate = Attendance.objects.filter(
            enrollment=enrollment,
            status=True
        ).count() / Attendance.objects.filter(
            enrollment=enrollment
        ).count()
        
        assessments = Assessment.objects.filter(enrollment=enrollment)
        avg_performance = assessments.aggregate(
            avg_score=models.Avg(models.F('obtained_marks') / models.F('max_marks'))
        )['avg_score'] or 0
        
        # Define success (1) if grade is A or B, failure (0) otherwise
        success = 1 if enrollment.grade in ['A', 'B'] else 0
        
        all_data.append({
            'attendance_rate': attendance_rate,
            'avg_performance': avg_performance,
            'current_semester': enrollment.student.studentprofile.current_semester,
            'previous_cgpa': enrollment.student.studentprofile.cgpa,
            'success': success
        })
    
    df = pd.DataFrame(all_data)
    
    # Split features and target
    X = df.drop('success', axis=1)
    y = df['success']
    
    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train model
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train_scaled, y_train)
    
    return model, scaler

def predict_student_performance(student_id):
    """Predict student performance."""
    # Get student data
    student_data = prepare_student_data(student_id)
    
    if student_data.empty:
        return None
    
    # Train model and get scaler
    model, scaler = train_model()
    
    # Scale student data
    student_data_scaled = scaler.transform(student_data)
    
    # Make prediction
    prediction = model.predict_proba(student_data_scaled)
    
    # Return probability of success
    return prediction[0][1]  # Probability of success (class 1)