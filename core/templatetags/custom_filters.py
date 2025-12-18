from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Retrieve a value from a dictionary using a key, ensuring string conversion."""
    try:
        return dictionary[str(key)]  # Ensure key is treated as a string
    except (KeyError, TypeError):
        return None  # Return None if the key doesn't exist




@register.filter
def calculate_total_grade(enrollment):
    total = 0
    for grade in enrollment.grade_set.all():
        total += (grade.score * grade.component.weight / 100)
    return total