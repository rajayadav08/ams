from django.contrib import admin
from django.apps import apps

# Get all models from the current app
app_models = apps.get_app_config('core').get_models()

for model in app_models:
    try:
        admin.site.register(model)
    except admin.sites.AlreadyRegistered:
        pass  # Ignore if model is already registered




admin.site.site_header = "AMS Admin"  # Title on the admin login page
admin.site.site_title = "AMS Admin Portal"  # Title in the browser tab
admin.site.index_title = "Welcome to AMS Admin Dashboard"  # Title on the admin home page