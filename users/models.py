from django.db import models
from django.contrib.auth.models import User
from django.db.models import Count
from datetime import timedelta
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class Profile(models.Model):
    """User profile extending Django's built-in User."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    ROLE_MOTHER = 'mother'
    ROLE_PROVIDER = 'provider'
    ROLE_CHOICES = (
        (ROLE_MOTHER, 'Mother'),
        (ROLE_PROVIDER, 'Healthcare Provider'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MOTHER)
    full_name = models.CharField(max_length=150, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    bio = models.TextField(blank=True)
    # Common location identifier used to match mothers to providers (PHM)
    area_code = models.CharField(max_length=20, blank=True, help_text="Geographic/service area code")
    # Assigned healthcare provider (PHM) for mothers. Null for providers or unassigned mothers
    assigned_provider = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='assigned_mothers')
    # Onboarding state
    onboarding_completed = models.BooleanField(default=False)
    # Pregnancy details
    is_pregnant = models.BooleanField(default=False)
    lmp_date = models.DateField(null=True, blank=True, help_text="Last menstrual period (LMP)")
    estimated_due_date = models.DateField(null=True, blank=True, help_text="Estimated due date (EDD)")
    gestational_weeks = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Gestational age in weeks")
    pregnancy_notes = models.TextField(blank=True)

    def __str__(self) -> str:
        return f"Profile({self.user.username})"

    def calculate_edd_from_lmp(self):
        """Return calculated EDD based on LMP (Naegelé's rule: LMP + 280 days)."""
        if self.lmp_date:
            return self.lmp_date + timedelta(days=280)
        return None

    def auto_assign_provider(self):
        """Assign a provider (PHM) based on matching area_code. If multiple providers match,
        assign the one with the fewest currently assigned mothers. If no match, leave unassigned.
        Only applies when the profile role is mother."""
        if self.role != self.ROLE_MOTHER or not self.area_code:
            return

        provider_qs = (
            Profile.objects
            .filter(role=self.ROLE_PROVIDER, area_code__iexact=self.area_code)
            .select_related('user')
        )
        if not provider_qs.exists():
            self.assigned_provider = None
            return

        # Choose provider with least assigned mothers
        provider_counts = (
            provider_qs
            .values('user')
            .annotate(num_assigned=Count('user__assigned_mothers'))
            .order_by('num_assigned')
        )
        if not provider_counts:
            # Fallback to first provider
            self.assigned_provider = provider_qs.first().user
            return
        best_provider_user_id = provider_counts[0]['user']
        try:
            best_provider_profile = provider_qs.get(user__id=best_provider_user_id)
            self.assigned_provider = best_provider_profile.user
        except Profile.DoesNotExist:
            self.assigned_provider = provider_qs.first().user


class HealthData(models.Model):
    """Model for tracking various health metrics during pregnancy."""
    mother = models.ForeignKey(User, on_delete=models.CASCADE, related_name='health_data')
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Vital signs
    blood_pressure_systolic = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Systolic BP (mmHg)")
    blood_pressure_diastolic = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Diastolic BP (mmHg)")
    heart_rate = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Heart rate (bpm)")
    temperature = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Temperature (°C)")
    
    # Weight and measurements
    weight = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Weight (kg)")
    fundal_height = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Fundal height (cm)")
    
    # Urine tests
    urine_protein = models.CharField(max_length=20, null=True, blank=True, choices=[
        ('negative', 'Negative'),
        ('trace', 'Trace'),
        ('1+', '1+'),
        ('2+', '2+'),
        ('3+', '3+'),
        ('4+', '4+'),
    ])
    urine_glucose = models.CharField(max_length=20, null=True, blank=True, choices=[
        ('negative', 'Negative'),
        ('trace', 'Trace'),
        ('1+', '1+'),
        ('2+', '2+'),
        ('3+', '3+'),
        ('4+', '4+'),
    ])
    
    # Blood tests
    hemoglobin = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Hemoglobin (g/dL)")
    blood_glucose = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Blood glucose (mg/dL)")
    
    # Fetal assessment
    fetal_heart_rate = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Fetal heart rate (bpm)")
    fetal_movement = models.CharField(max_length=20, null=True, blank=True, choices=[
        ('normal', 'Normal'),
        ('decreased', 'Decreased'),
        ('increased', 'Increased'),
        ('none', 'No movement'),
    ])
    
    # Additional notes
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-date', '-created_at']
        unique_together = ['mother', 'date']
    
    def __str__(self):
        return f"Health Data - {self.mother.username} - {self.date}"
    
    @property
    def blood_pressure(self):
        """Return formatted blood pressure string."""
        if self.blood_pressure_systolic and self.blood_pressure_diastolic:
            return f"{self.blood_pressure_systolic}/{self.blood_pressure_diastolic}"
        return None


class SymptomLog(models.Model):
    """Model for tracking symptoms and their severity."""
    SEVERITY_CHOICES = [
        (1, 'Mild'),
        (2, 'Moderate'),
        (3, 'Severe'),
        (4, 'Very Severe'),
    ]
    
    mother = models.ForeignKey(User, on_delete=models.CASCADE, related_name='symptom_logs')
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Symptom details
    symptom_name = models.CharField(max_length=100, help_text="Name of the symptom")
    severity = models.PositiveSmallIntegerField(choices=SEVERITY_CHOICES, help_text="Severity level")
    duration_hours = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Duration in hours")
    
    # Symptom categories
    SYMPTOM_CATEGORIES = [
        ('nausea', 'Nausea/Vomiting'),
        ('fatigue', 'Fatigue'),
        ('back_pain', 'Back Pain'),
        ('swelling', 'Swelling'),
        ('headache', 'Headache'),
        ('bleeding', 'Bleeding'),
        ('contractions', 'Contractions'),
        ('breathing', 'Breathing Issues'),
        ('digestive', 'Digestive Issues'),
        ('urinary', 'Urinary Issues'),
        ('other', 'Other'),
    ]
    category = models.CharField(max_length=20, choices=SYMPTOM_CATEGORIES, default='other')
    
    # Additional details
    description = models.TextField(blank=True, help_text="Detailed description of the symptom")
    triggers = models.TextField(blank=True, help_text="What triggered or worsened the symptom")
    relief_methods = models.TextField(blank=True, help_text="What helped relieve the symptom")
    
    # Medical attention
    requires_attention = models.BooleanField(default=False, help_text="Whether this symptom requires medical attention")
    contacted_provider = models.BooleanField(default=False, help_text="Whether provider was contacted about this symptom")
    
    class Meta:
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.symptom_name} - {self.mother.username} - {self.date}"
    
    @property
    def severity_display(self):
        """Return severity level as string."""
        return dict(self.SEVERITY_CHOICES).get(self.severity, 'Unknown')


class Appointment(models.Model):
    """Model for tracking prenatal appointments."""
    mother = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    date = models.DateTimeField(help_text="Appointment date and time")
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Appointment details
    appointment_type = models.CharField(max_length=50, choices=[
        ('initial', 'Initial Visit'),
        ('follow_up', 'Follow-up Visit'),
        ('ultrasound', 'Ultrasound'),
        ('lab_work', 'Lab Work'),
        ('consultation', 'Consultation'),
        ('emergency', 'Emergency Visit'),
        ('other', 'Other'),
    ])
    
    provider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='provided_appointments')
    location = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    
    # Status
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    
    # Reminders
    reminder_sent = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['date']
    
    def __str__(self):
        return f"{self.appointment_type} - {self.mother.username} - {self.date}"


class Medication(models.Model):
    """Model for tracking medications during pregnancy."""
    mother = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medications')
    name = models.CharField(max_length=200, help_text="Medication name")
    dosage = models.CharField(max_length=100, help_text="Dosage information")
    frequency = models.CharField(max_length=100, help_text="How often to take")
    start_date = models.DateField(help_text="When to start taking")
    end_date = models.DateField(null=True, blank=True, help_text="When to stop taking (if applicable)")
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Prescription details
    prescribed_by = models.CharField(max_length=200, blank=True, help_text="Who prescribed this medication")
    prescription_notes = models.TextField(blank=True, help_text="Additional notes from prescription")
    
    # Status
    is_active = models.BooleanField(default=True, help_text="Whether currently taking this medication")
    
    # Side effects
    side_effects = models.TextField(blank=True, help_text="Any side effects experienced")
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.name} - {self.mother.username}"
    
    @property
    def is_current(self):
        """Check if medication is currently active."""
        today = timezone.now().date()
        return (self.is_active and 
                self.start_date <= today and 
                (self.end_date is None or self.end_date >= today))


class HealthGoal(models.Model):
    """Model for tracking health goals during pregnancy."""
    mother = models.ForeignKey(User, on_delete=models.CASCADE, related_name='health_goals')
    title = models.CharField(max_length=200, help_text="Goal title")
    description = models.TextField(help_text="Detailed description of the goal")
    created_at = models.DateTimeField(auto_now_add=True)
    target_date = models.DateField(null=True, blank=True, help_text="Target completion date")
    
    # Goal categories
    CATEGORY_CHOICES = [
        ('nutrition', 'Nutrition'),
        ('exercise', 'Exercise'),
        ('mental_health', 'Mental Health'),
        ('sleep', 'Sleep'),
        ('stress_management', 'Stress Management'),
        ('education', 'Education'),
        ('other', 'Other'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    
    # Progress tracking
    is_completed = models.BooleanField(default=False)
    completion_date = models.DateField(null=True, blank=True)
    progress_notes = models.TextField(blank=True, help_text="Notes on progress towards this goal")
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.mother.username}"
