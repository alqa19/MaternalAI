from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from datetime import date, timedelta
from django.utils import timezone

from .models import Profile, HealthData, SymptomLog, Appointment, Medication, HealthGoal


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES, required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "role")

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with that email already exists.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = (
            "role",
            "area_code",
            "full_name",
            "phone_number",
            "bio",
            "is_pregnant",
            "lmp_date",
            "estimated_due_date",
            "gestational_weeks",
            "pregnancy_notes",
        )
        widgets = {
            "lmp_date": forms.DateInput(attrs={"type": "date"}),
            "estimated_due_date": forms.DateInput(attrs={"type": "date"}),
            "pregnancy_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        is_pregnant = cleaned_data.get("is_pregnant")
        lmp_date = cleaned_data.get("lmp_date")
        estimated_due_date = cleaned_data.get("estimated_due_date")
        gestational_weeks = cleaned_data.get("gestational_weeks")

        if not is_pregnant:
            # Clear pregnancy-related data if not pregnant
            cleaned_data["lmp_date"] = None
            cleaned_data["estimated_due_date"] = None
            cleaned_data["gestational_weeks"] = None
            # Keep notes optional; clear for consistency
            cleaned_data["pregnancy_notes"] = ""
            return cleaned_data

        # If pregnant, compute missing fields when possible
        if is_pregnant and lmp_date and not estimated_due_date:
            cleaned_data["estimated_due_date"] = lmp_date + timedelta(days=280)
            estimated_due_date = cleaned_data["estimated_due_date"]

        # Basic consistency validation
        if lmp_date and estimated_due_date and estimated_due_date < lmp_date:
            self.add_error("estimated_due_date", "EDD cannot be earlier than LMP.")

        if is_pregnant and lmp_date and not gestational_weeks:
            days = (date.today() - lmp_date).days
            weeks = max(0, days // 7)
            cleaned_data["gestational_weeks"] = weeks

        return cleaned_data


class OnboardingForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = (
            "full_name",
            "area_code",
            "is_pregnant",
            "lmp_date",
            "estimated_due_date",
            "gestational_weeks",
            "pregnancy_notes",
        )
        widgets = {
            "lmp_date": forms.DateInput(attrs={"type": "date"}),
            "estimated_due_date": forms.DateInput(attrs={"type": "date"}),
            "pregnancy_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        is_pregnant = cleaned_data.get("is_pregnant")
        lmp_date = cleaned_data.get("lmp_date")
        estimated_due_date = cleaned_data.get("estimated_due_date")
        gestational_weeks = cleaned_data.get("gestational_weeks")

        if not is_pregnant:
            cleaned_data["lmp_date"] = None
            cleaned_data["estimated_due_date"] = None
            cleaned_data["gestational_weeks"] = None
            cleaned_data["pregnancy_notes"] = ""
            return cleaned_data

        if is_pregnant and lmp_date and not estimated_due_date:
            cleaned_data["estimated_due_date"] = lmp_date + timedelta(days=280)

        if lmp_date and estimated_due_date and estimated_due_date < lmp_date:
            self.add_error("estimated_due_date", "EDD cannot be earlier than LMP.")

        if is_pregnant and lmp_date and not gestational_weeks:
            days = (date.today() - lmp_date).days
            weeks = max(0, days // 7)
            cleaned_data["gestational_weeks"] = weeks

        return cleaned_data


class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_user_id = self.instance.pk if self.instance else None

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.current_user_id:
            qs = qs.exclude(pk=self.current_user_id)
        if qs.exists():
            raise forms.ValidationError("This email is already in use by another account.")
        return email


# Health Tracking Forms

class HealthDataForm(forms.ModelForm):
    class Meta:
        model = HealthData
        fields = [
            'date', 'blood_pressure_systolic', 'blood_pressure_diastolic', 'heart_rate', 'temperature',
            'weight', 'fundal_height', 'urine_protein', 'urine_glucose', 'hemoglobin', 'blood_glucose',
            'fetal_heart_rate', 'fetal_movement', 'notes'
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'blood_pressure_systolic': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '120'}),
            'blood_pressure_diastolic': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '80'}),
            'heart_rate': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '70'}),
            'temperature': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '37.0', 'step': '0.1'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '65.5', 'step': '0.1'}),
            'fundal_height': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '25.0', 'step': '0.1'}),
            'urine_protein': forms.Select(attrs={'class': 'form-control'}),
            'urine_glucose': forms.Select(attrs={'class': 'form-control'}),
            'hemoglobin': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '12.5', 'step': '0.1'}),
            'blood_glucose': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '95.0', 'step': '0.1'}),
            'fetal_heart_rate': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '140'}),
            'fetal_movement': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Additional notes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['date'].initial = timezone.now().date()


class SymptomLogForm(forms.ModelForm):
    class Meta:
        model = SymptomLog
        fields = [
            'date', 'symptom_name', 'severity', 'duration_hours', 'category', 'description',
            'triggers', 'relief_methods', 'requires_attention', 'contacted_provider'
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'symptom_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Morning sickness'}),
            'severity': forms.Select(attrs={'class': 'form-control'}),
            'duration_hours': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '2'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe the symptom in detail...'}),
            'triggers': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'What triggered or worsened this symptom?'}),
            'relief_methods': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'What helped relieve this symptom?'}),
            'requires_attention': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'contacted_provider': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['date'].initial = timezone.now().date()


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = [
            'date', 'appointment_type', 'provider', 'location', 'notes', 'status'
        ]
        widgets = {
            'date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'appointment_type': forms.Select(attrs={'class': 'form-control'}),
            'provider': forms.Select(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Hospital/Clinic name and address'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Appointment notes...'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter providers to only show healthcare providers
        self.fields['provider'].queryset = User.objects.filter(profile__role='provider')
        if not self.instance.pk:
            self.fields['date'].initial = timezone.now().strftime('%Y-%m-%dT%H:%M')


class MedicationForm(forms.ModelForm):
    class Meta:
        model = Medication
        fields = [
            'name', 'dosage', 'frequency', 'start_date', 'end_date', 'prescribed_by',
            'prescription_notes', 'is_active', 'side_effects'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Medication name'}),
            'dosage': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 500mg'}),
            'frequency': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Twice daily'}),
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'prescribed_by': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Doctor name'}),
            'prescription_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Notes from prescription...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'side_effects': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Any side effects experienced...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['start_date'].initial = timezone.now().date()


class HealthGoalForm(forms.ModelForm):
    class Meta:
        model = HealthGoal
        fields = [
            'title', 'description', 'target_date', 'category', 'is_completed', 'progress_notes'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Goal title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe your health goal...'}),
            'target_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'is_completed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'progress_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Notes on your progress...'}),
        }


