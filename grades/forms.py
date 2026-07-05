from django import forms

from courses.models import Enrollment


class GradeEntryForm(forms.Form):
    """Validates a single grade value submitted from the faculty roster
    page. Kept in the `grades` app per the project's module boundaries —
    the Enrollment.grade *field* lives on courses.Enrollment, but grade
    *entry/validation logic* belongs here."""

    grade = forms.ChoiceField(choices=Enrollment.Grade.choices, required=False)
