import numpy as np
import pandas as pd
from django.core.management.base import BaseCommand
from core.models import Enrollment, Attendance, Assessment, Alert
from django.contrib.auth import get_user_model
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import joblib
import matplotlib.pyplot as plt
from django.db.models import Sum, Count, IntegerField, F
from django.db.models.functions import Cast
import os

User = get_user_model()

class Command(BaseCommand):
    help = "Train a machine learning model to predict at-risk students"

    def add_arguments(self, parser):
        # Optional arguments
        parser.add_argument('--filename', type=str, help="Path to CSV file")
        parser.add_argument('--attendance', type=int, help="Attendance percentage for prediction")
        parser.add_argument('--marks', type=int, help="Marks for prediction")

    def handle(self, *args, **kwargs):
        filename = kwargs.get('filename')
        attendance_input = kwargs.get('attendance')
        marks_input = kwargs.get('marks')

        if filename:
            self.stdout.write(self.style.SUCCESS(f"Loading data from file: {filename}"))
            # Load the data from the CSV file
            df = pd.read_csv(filename)
            X = df[['attendance', 'avg_marks']].values
            y = df['labels'].values
        else:
            self.stdout.write(self.style.SUCCESS("Fetching data from the database..."))

            # Load Attendance Data and calculate attendance percentage
            attendance_data = (
                Attendance.objects.annotate(
                    present_count=Sum(Cast('status', IntegerField())),
                    total_count=Count('date')
                )
                .values("enrollment_id", "present_count", "total_count")
                .annotate(
                    attendance_percentage=100 * F('present_count') / F('total_count')
                )
            )

            # Load Assessment Data with Average Marks Calculation
            assessment_data = (
                Assessment.objects.values("enrollment_id")
                .annotate(avg_marks=100 * Sum("obtained_marks") / Sum("max_marks"))
                .values("enrollment_id", "avg_marks")
            )

            # Load Final Grades as Labels and prepare student data
            enrollments = Enrollment.objects.all()
            student_data = []
            labels = []

            for enrollment in enrollments:
                # Fetch attendance percentage and average marks for each student
                attendance = next(
                    (a["attendance_percentage"] for a in attendance_data if a["enrollment_id"] == enrollment.id),
                    0,
                )
                avg_marks = next(
                    (a["avg_marks"] for a in assessment_data if a["enrollment_id"] == enrollment.id),
                    0,
                )

                student_data.append([attendance, avg_marks])
                labels.append(1 if enrollment.final_grade in ["D", "F"] else 0)

            df = pd.DataFrame(student_data, columns=["attendance", "avg_marks"])
            y = np.array(labels)

        # Fill missing values with 0
        df = df.fillna(0)

        # Write the data to CSV before training the model
        training_data = df.copy()
        training_data['labels'] = y
        training_data.to_csv("student_training_data.csv", index=False)
        self.stdout.write(self.style.SUCCESS("Training data saved to student_training_data.csv"))

        # Train the Model
        X_train, X_test, y_train, y_test = train_test_split(df[['attendance', 'avg_marks']], y, test_size=0.2, random_state=42)
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)

        # Evaluate the Model
        y_pred = model.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        self.stdout.write(self.style.SUCCESS(f"Model trained with accuracy: {acc:.2f}"))

        # Save the Model
        joblib.dump(model, "risk_model.pkl")
        self.stdout.write(self.style.SUCCESS("Model saved as risk_model.pkl"))

        # If attendance and marks are passed, perform prediction
        if attendance_input is not None and marks_input is not None:
            test_data = np.array([[attendance_input, marks_input]])

            # Ensure consistency in feature columns
            if test_data.shape[1] == X_train.shape[1]:
                prediction = model.predict(test_data)
                result = "At Risk" if prediction[0] == 1 else "Not At Risk"
                
                # Print in green or red
                color = '\033[92m' if prediction[0] == 0 else '\033[91m'  # Green for "Not At Risk", Red for "At Risk"
                self.stdout.write(self.style.SUCCESS(f"{color}{result}\033[0m"))
            else:
                self.stdout.write(self.style.ERROR(f"Test data has incorrect number of features. Expected {X_train.shape[1]} features, got {test_data.shape[1]}"))

            # Plot Decision Boundary (for two features: attendance and marks)
            self.plot_decision_boundary(X_train, y_train, model)

    def plot_decision_boundary(self, X_train, y_train, model):
        # Create a mesh grid for plotting
        x_min, x_max = X_train['attendance'].min() - 1, X_train['attendance'].max() + 1
        y_min, y_max = X_train['avg_marks'].min() - 1, X_train['avg_marks'].max() + 1
        xx, yy = np.meshgrid(np.arange(x_min, x_max, 0.1),
                             np.arange(y_min, y_max, 0.1))

        Z = model.predict(np.c_[xx.ravel(), yy.ravel()])
        Z = Z.reshape(xx.shape)

        # Plot the decision boundary
        plt.contourf(xx, yy, Z, alpha=0.75)
        plt.scatter(X_train['attendance'], X_train['avg_marks'], c=y_train, edgecolors='k', marker='o', s=50, cmap='coolwarm')
        plt.title("Decision Boundary and Training Data")
        plt.xlabel("Attendance (%)")
        plt.ylabel("Marks (%)")
        plt.colorbar()
        plt.show()
