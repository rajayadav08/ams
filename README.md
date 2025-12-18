
### Academic Monitoring System
# How to Run the Django Application

## Prerequisites
Ensure you have the following installed on your system:
- Python (>=3.x)
- pip (Python package manager)
- virtualenv (optional but recommended)
- PostgreSQL/MySQL/SQLite (depending on your database configuration)

## Setup and Installation

1. **Download the Code**
   ```sh
   download the source code zip and extract
   cd academic_monitoring_system
   ```

2. **Create a Virtual Environment (Optional but Recommended)**
   ```sh
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```sh
   pip install -r requirements.txt
   ```

4. **Configure Database**
   - Update `settings.py` with your database credentials.
   - Apply migrations:
     ```sh
     python manage.py migrate
     ```

5. **Create a Superuser (Optional for Admin Access)**
   ```sh
   python manage.py createsuperuser
   ```
   Follow the prompts to set up an admin user.

6. **Run the Development Server**
   ```sh
   python manage.py runserver
   ```
   The app will be available at `http://127.0.0.1:8000/`

## Additional Commands

### Train the Risk Model
   ```sh
   python manage.py train_risk_model --filename training_data.csv --attendance 90 --marks 80
   ```
   This will train the model and create a model file.



## Running Tests
   ```sh
   python manage.py test core.tests --verbosity=3
   ```
   This will run unit tests.

