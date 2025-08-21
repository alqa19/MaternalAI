from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import Profile, HealthData, SymptomLog, Appointment, Medication, HealthGoal


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "area_code", "assigned_provider", "onboarding_completed")
    list_filter = ("role", "area_code", "onboarding_completed")
    search_fields = ("user__username", "full_name", "phone_number", "area_code", "assigned_provider__username")

    @admin.action(description="Auto-assign providers for selected mothers")
    def auto_assign_selected(self, request, queryset):
        updated = 0
        for profile in queryset.select_related('user'):
            if profile.role == Profile.ROLE_MOTHER:
                profile.auto_assign_provider()
                profile.save()
                updated += 1
        self.message_user(request, f"Auto-assigned providers for {updated} profile(s).")

    actions = ["auto_assign_selected"]


class HealthDataAdmin(admin.ModelAdmin):
    list_display = ('mother', 'date', 'blood_pressure', 'weight', 'temperature', 'heart_rate')
    list_filter = ('date', 'mother', 'urine_protein', 'urine_glucose', 'fetal_movement')
    search_fields = ('mother__username', 'mother__first_name', 'mother__last_name', 'notes')
    date_hierarchy = 'date'
    ordering = ('-date',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('mother', 'date')
        }),
        ('Vital Signs', {
            'fields': ('blood_pressure_systolic', 'blood_pressure_diastolic', 'heart_rate', 'temperature')
        }),
        ('Measurements', {
            'fields': ('weight', 'fundal_height')
        }),
        ('Urine Tests', {
            'fields': ('urine_protein', 'urine_glucose')
        }),
        ('Blood Tests', {
            'fields': ('hemoglobin', 'blood_glucose')
        }),
        ('Fetal Assessment', {
            'fields': ('fetal_heart_rate', 'fetal_movement')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )


class SymptomLogAdmin(admin.ModelAdmin):
    list_display = ('mother', 'symptom_name', 'date', 'severity', 'category', 'requires_attention')
    list_filter = ('date', 'severity', 'category', 'requires_attention', 'contacted_provider')
    search_fields = ('mother__username', 'symptom_name', 'description')
    date_hierarchy = 'date'
    ordering = ('-date',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('mother', 'date', 'symptom_name', 'severity', 'category')
        }),
        ('Details', {
            'fields': ('duration_hours', 'description', 'triggers', 'relief_methods')
        }),
        ('Medical Attention', {
            'fields': ('requires_attention', 'contacted_provider')
        }),
    )


class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('mother', 'appointment_type', 'date', 'provider', 'status')
    list_filter = ('date', 'appointment_type', 'status', 'provider')
    search_fields = ('mother__username', 'location', 'notes')
    date_hierarchy = 'date'
    ordering = ('date',)
    
    fieldsets = (
        ('Appointment Details', {
            'fields': ('mother', 'date', 'appointment_type', 'provider', 'location')
        }),
        ('Status', {
            'fields': ('status', 'reminder_sent')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )


class MedicationAdmin(admin.ModelAdmin):
    list_display = ('mother', 'name', 'dosage', 'frequency', 'start_date', 'is_active')
    list_filter = ('start_date', 'is_active', 'prescribed_by')
    search_fields = ('mother__username', 'name', 'prescribed_by')
    date_hierarchy = 'start_date'
    ordering = ('-start_date',)
    
    fieldsets = (
        ('Medication Information', {
            'fields': ('mother', 'name', 'dosage', 'frequency')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date')
        }),
        ('Prescription', {
            'fields': ('prescribed_by', 'prescription_notes')
        }),
        ('Status', {
            'fields': ('is_active', 'side_effects')
        }),
    )


class HealthGoalAdmin(admin.ModelAdmin):
    list_display = ('mother', 'title', 'category', 'target_date', 'is_completed')
    list_filter = ('category', 'is_completed', 'created_at')
    search_fields = ('mother__username', 'title', 'description')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Goal Information', {
            'fields': ('mother', 'title', 'description', 'category')
        }),
        ('Timeline', {
            'fields': ('target_date',)
        }),
        ('Progress', {
            'fields': ('is_completed', 'completion_date', 'progress_notes')
        }),
    )


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# Register new models
admin.site.register(HealthData, HealthDataAdmin)
admin.site.register(SymptomLog, SymptomLogAdmin)
admin.site.register(Appointment, AppointmentAdmin)
admin.site.register(Medication, MedicationAdmin)
admin.site.register(HealthGoal, HealthGoalAdmin)
