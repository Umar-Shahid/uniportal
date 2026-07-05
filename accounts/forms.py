from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Department, User


class StyledAuthenticationForm(AuthenticationForm):
    """Adds Bootstrap classes to the default login form's widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "autofocus": True, "placeholder": "Username"}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Password"}
        )


class AdminUserCreateForm(UserCreationForm):
    """Used by admins on the User Management CRUD page to create a user
    of any role."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email", "first_name", "last_name", "role", "department", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (existing + " form-control").strip()
        self.fields["role"].widget.attrs["class"] = "form-select"
        self.fields["department"].widget.attrs["class"] = "form-select"
        self.fields["department"].required = False


class AdminUserUpdateForm(forms.ModelForm):
    """Used by admins to edit an existing user's role/department/profile
    fields without touching their password."""

    class Meta:
        model = User
        fields = [
            "username", "email", "first_name", "last_name",
            "role", "department", "phone", "is_active",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "is_active":
                continue
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (existing + " form-control").strip()
        self.fields["role"].widget.attrs["class"] = "form-select"
        self.fields["department"].widget.attrs["class"] = "form-select"
        self.fields["department"].required = False
        self.fields["is_active"].widget.attrs["class"] = "form-check-input"


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name", "code"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
        }
