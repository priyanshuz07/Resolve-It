from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Complaint


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username"]


class ComplaintForm(forms.ModelForm):
    category = forms.ChoiceField(choices=Complaint.Category.choices, widget=forms.RadioSelect)

    class Meta:
        model = Complaint
        fields = ["category", "title", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"maxlength": 150}),
            "description": forms.Textarea(attrs={"rows": 6, "minlength": 20}),
        }

    def clean_description(self):
        text = self.cleaned_data["description"].strip()
        if len(text) < 20:
            raise forms.ValidationError("Please describe the problem in at least 20 characters.")
        return text
