from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import timedelta, date
from functools import wraps
import random
import json

from .forms import (
    RegistrationForm, ProfileForm, UserUpdateForm, OnboardingForm,
    HealthDataForm, SymptomLogForm, AppointmentForm, MedicationForm, HealthGoalForm
)
from .models import HealthData, SymptomLog, Appointment, Medication, HealthGoal


def welcome(request):
    """Welcome page with motivational quotes and interactive elements."""
    quotes = [
        "Every kick, every flutter, every moment - you're growing a miracle.",
        "Your body is doing something amazing. Trust it.",
        "You are stronger than you know, and your baby is proof of that strength.",
        "Every day brings you closer to meeting the love of your life.",
        "You're not just growing a baby, you're growing into a mother.",
        "Your journey is unique, beautiful, and perfectly yours.",
        "The moment a child is born, the mother is also born. She never existed before.",
        "Pregnancy is a beautiful journey that begins with a single heartbeat.",
        "You are creating life. There is nothing more powerful than that.",
        "Every pregnancy is different, every mother is different, every story is beautiful.",
    ]
    
    # Check if user is logged in and has completed onboarding
    user_is_logged_in = request.user.is_authenticated
    show_setup_button = user_is_logged_in and hasattr(request.user, 'profile') and not request.user.profile.onboarding_completed
    show_dashboard_button = user_is_logged_in and hasattr(request.user, 'profile') and request.user.profile.onboarding_completed
    
    return render(request, 'users/welcome.html', {
        'quote': random.choice(quotes),
        'user_is_logged_in': user_is_logged_in,
        'show_setup_button': show_setup_button,
        'show_dashboard_button': show_dashboard_button,
    })


class UserLoginView(LoginView):
    template_name = 'users/login.html'
    def get_success_url(self):
        user = self.request.user
        if hasattr(user, 'profile'):
            if not user.profile.onboarding_completed:
                return reverse_lazy('users:onboarding')
            if user.profile.role == 'mother':
                return reverse_lazy('users:mother_dashboard')
            if user.profile.role == 'provider':
                return reverse_lazy('users:provider_dashboard')
        return super().get_success_url()


class UserLogoutView(LogoutView):
    next_page = '/'  # Redirect to root URL (welcome page) after logout


def role_required(required_role):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('users:login')
            if not hasattr(request.user, 'profile'):
                messages.error(request, 'No profile associated with this account.')
                return redirect('users:profile')
            if request.user.profile.role != required_role:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('users:profile')
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Persist selected role on the user's profile
            selected_role = form.cleaned_data.get('role')
            user.profile.role = selected_role
            user.profile.save()
            login(request, user)
            messages.success(request, 'Welcome! Your account has been created.')
            return redirect('users:welcome')
    else:
        form = RegistrationForm()
    return render(request, 'users/register.html', {'form': form})


@login_required
def profile(request):
    return render(request, 'users/profile.html')


@login_required
def edit_profile(request):
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, instance=request.user.profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile = profile_form.save(commit=False)
            # Re-evaluate provider assignment when area/role changes for mothers
            profile.auto_assign_provider()
            profile.save()
            messages.success(request, 'Profile updated.')
            return redirect('users:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileForm(instance=request.user.profile)
    return render(request, 'users/edit_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })


@login_required
@role_required('mother')
def mother_dashboard(request):
    # Get recent health data and symptoms
    recent_health_data = HealthData.objects.filter(mother=request.user).order_by('-date')[:5]
    recent_symptoms = SymptomLog.objects.filter(mother=request.user).order_by('-date')[:5]
    upcoming_appointments = Appointment.objects.filter(
        mother=request.user, 
        date__gte=timezone.now(),
        status='scheduled'
    ).order_by('date')[:3]
    current_medications = Medication.objects.filter(mother=request.user, is_active=True)
    active_goals = HealthGoal.objects.filter(mother=request.user, is_completed=False)
    
    # Get summary statistics
    total_health_records = HealthData.objects.filter(mother=request.user).count()
    total_symptoms = SymptomLog.objects.filter(mother=request.user).count()
    completed_appointments = Appointment.objects.filter(mother=request.user, status='completed').count()
    
    context = {
        'recent_health_data': recent_health_data,
        'recent_symptoms': recent_symptoms,
        'upcoming_appointments': upcoming_appointments,
        'current_medications': current_medications,
        'active_goals': active_goals,
        'total_health_records': total_health_records,
        'total_symptoms': total_symptoms,
        'completed_appointments': completed_appointments,
    }
    
    return render(request, 'users/mother_dashboard.html', context)


@login_required
@role_required('provider')
def provider_dashboard(request):
    assigned_mothers = request.user.assigned_mothers.select_related('user').all()
    return render(request, 'users/provider_dashboard.html', {
        'assigned_mothers': assigned_mothers,
    })


@login_required
def onboarding(request):
    # Skip if already completed
    if getattr(request.user.profile, 'onboarding_completed', False):
        return redirect('users:profile')

    if request.method == 'POST':
        form = OnboardingForm(request.POST, instance=request.user.profile)
        if form.is_valid():
            profile = form.save(commit=False)
            # Ensure role-specific defaults: keep current role
            if profile.role == 'mother':
                profile.auto_assign_provider()
            profile.onboarding_completed = True
            profile.save()
            messages.success(request, 'Setup complete!')
            # Redirect to role dashboards if desired
            if profile.role == 'mother':
                return redirect('users:mother_dashboard')
            if profile.role == 'provider':
                return redirect('users:provider_dashboard')
            return redirect('users:profile')
    else:
        # Prepopulate from profile
        form = OnboardingForm(instance=request.user.profile)

    return render(request, 'users/onboarding.html', {'form': form})


@login_required
@role_required('mother')
def reassign_provider(request):
    if request.method != 'POST':
        return redirect('users:profile')
    profile = request.user.profile
    if not profile.area_code:
        messages.error(request, 'Please set your area code before auto-assigning a provider.')
        return redirect('users:edit_profile')
    profile.auto_assign_provider()
    profile.save()
    if profile.assigned_provider:
        messages.success(request, f"Assigned provider: {profile.assigned_provider.username}")
    else:
        messages.warning(request, 'No matching provider found for your area yet.')
    return redirect('users:profile')


# Digital Mother's Book Views

@login_required
@role_required('mother')
def health_book_dashboard(request):
    """Main dashboard for the Digital Mother's Book."""
    # Get recent data for quick overview
    recent_health_data = HealthData.objects.filter(mother=request.user).order_by('-date')[:3]
    recent_symptoms = SymptomLog.objects.filter(mother=request.user).order_by('-date')[:3]
    upcoming_appointments = Appointment.objects.filter(
        mother=request.user, 
        date__gte=timezone.now(),
        status='scheduled'
    ).order_by('date')[:5]
    
    # Get summary statistics
    health_data_count = HealthData.objects.filter(mother=request.user).count()
    symptoms_count = SymptomLog.objects.filter(mother=request.user).count()
    appointments_count = Appointment.objects.filter(mother=request.user).count()
    medications_count = Medication.objects.filter(mother=request.user).count()
    goals_count = HealthGoal.objects.filter(mother=request.user).count()
    
    context = {
        'recent_health_data': recent_health_data,
        'recent_symptoms': recent_symptoms,
        'upcoming_appointments': upcoming_appointments,
        'health_data_count': health_data_count,
        'symptoms_count': symptoms_count,
        'appointments_count': appointments_count,
        'medications_count': medications_count,
        'goals_count': goals_count,
    }
    
    return render(request, 'users/health_book_dashboard.html', context)


# Health Data Views

@login_required
@role_required('mother')
def health_data_list(request):
    """List all health data entries."""
    health_data = HealthData.objects.filter(mother=request.user).order_by('-date')
    return render(request, 'users/health_data_list.html', {'health_data': health_data})


@login_required
@role_required('mother')
def health_data_create(request):
    """Create a new health data entry."""
    if request.method == 'POST':
        form = HealthDataForm(request.POST)
        if form.is_valid():
            health_data = form.save(commit=False)
            health_data.mother = request.user
            health_data.save()
            messages.success(request, 'Health data recorded successfully.')
            return redirect('users:health_data_list')
    else:
        form = HealthDataForm()
    
    return render(request, 'users/health_data_form.html', {'form': form, 'title': 'Add Health Data'})


@login_required
@role_required('mother')
def health_data_update(request, pk):
    """Update an existing health data entry."""
    health_data = get_object_or_404(HealthData, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        form = HealthDataForm(request.POST, instance=health_data)
        if form.is_valid():
            form.save()
            messages.success(request, 'Health data updated successfully.')
            return redirect('users:health_data_list')
    else:
        form = HealthDataForm(instance=health_data)
    
    return render(request, 'users/health_data_form.html', {
        'form': form, 
        'title': 'Edit Health Data',
        'health_data': health_data
    })


@login_required
@role_required('mother')
def health_data_delete(request, pk):
    """Delete a health data entry."""
    health_data = get_object_or_404(HealthData, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        health_data.delete()
        messages.success(request, 'Health data deleted successfully.')
        return redirect('users:health_data_list')
    
    return render(request, 'users/health_data_confirm_delete.html', {'health_data': health_data})


# Symptom Log Views

@login_required
@role_required('mother')
def symptom_list(request):
    """List all symptom logs."""
    symptoms = SymptomLog.objects.filter(mother=request.user).order_by('-date')
    return render(request, 'users/symptom_list.html', {'symptoms': symptoms})


@login_required
@role_required('mother')
def symptom_create(request):
    """Create a new symptom log."""
    if request.method == 'POST':
        form = SymptomLogForm(request.POST)
        if form.is_valid():
            symptom = form.save(commit=False)
            symptom.mother = request.user
            symptom.save()
            messages.success(request, 'Symptom logged successfully.')
            return redirect('users:symptom_list')
    else:
        form = SymptomLogForm()
    
    return render(request, 'users/symptom_form.html', {'form': form, 'title': 'Log Symptom'})


@login_required
@role_required('mother')
def symptom_update(request, pk):
    """Update an existing symptom log."""
    symptom = get_object_or_404(SymptomLog, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        form = SymptomLogForm(request.POST, instance=symptom)
        if form.is_valid():
            form.save()
            messages.success(request, 'Symptom updated successfully.')
            return redirect('users:symptom_list')
    else:
        form = SymptomLogForm(instance=symptom)
    
    return render(request, 'users/symptom_form.html', {
        'form': form, 
        'title': 'Edit Symptom',
        'symptom': symptom
    })


@login_required
@role_required('mother')
def symptom_delete(request, pk):
    """Delete a symptom log."""
    symptom = get_object_or_404(SymptomLog, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        symptom.delete()
        messages.success(request, 'Symptom deleted successfully.')
        return redirect('users:symptom_list')
    
    return render(request, 'users/symptom_confirm_delete.html', {'symptom': symptom})


# Appointment Views

@login_required
@role_required('mother')
def appointment_list(request):
    """List all appointments."""
    appointments = Appointment.objects.filter(mother=request.user).order_by('date')
    return render(request, 'users/appointment_list.html', {'appointments': appointments})


@login_required
@role_required('mother')
def appointment_create(request):
    """Create a new appointment."""
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.mother = request.user
            appointment.save()
            messages.success(request, 'Appointment scheduled successfully.')
            return redirect('users:appointment_list')
    else:
        form = AppointmentForm()
    
    return render(request, 'users/appointment_form.html', {'form': form, 'title': 'Schedule Appointment'})


@login_required
@role_required('mother')
def appointment_update(request, pk):
    """Update an existing appointment."""
    appointment = get_object_or_404(Appointment, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        form = AppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Appointment updated successfully.')
            return redirect('users:appointment_list')
    else:
        form = AppointmentForm(instance=appointment)
    
    return render(request, 'users/appointment_form.html', {
        'form': form, 
        'title': 'Edit Appointment',
        'appointment': appointment
    })


@login_required
@role_required('mother')
def appointment_delete(request, pk):
    """Delete an appointment."""
    appointment = get_object_or_404(Appointment, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        appointment.delete()
        messages.success(request, 'Appointment cancelled successfully.')
        return redirect('users:appointment_list')
    
    return render(request, 'users/appointment_confirm_delete.html', {'appointment': appointment})


# Medication Views

@login_required
@role_required('mother')
def medication_list(request):
    """List all medications."""
    medications = Medication.objects.filter(mother=request.user).order_by('-start_date')
    return render(request, 'users/medication_list.html', {'medications': medications})


@login_required
@role_required('mother')
def medication_create(request):
    """Create a new medication record."""
    if request.method == 'POST':
        form = MedicationForm(request.POST)
        if form.is_valid():
            medication = form.save(commit=False)
            medication.mother = request.user
            medication.save()
            messages.success(request, 'Medication added successfully.')
            return redirect('users:medication_list')
    else:
        form = MedicationForm()
    
    return render(request, 'users/medication_form.html', {'form': form, 'title': 'Add Medication'})


@login_required
@role_required('mother')
def medication_update(request, pk):
    """Update an existing medication record."""
    medication = get_object_or_404(Medication, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        form = MedicationForm(request.POST, instance=medication)
        if form.is_valid():
            form.save()
            messages.success(request, 'Medication updated successfully.')
            return redirect('users:medication_list')
    else:
        form = MedicationForm(instance=medication)
    
    return render(request, 'users/medication_form.html', {
        'form': form, 
        'title': 'Edit Medication',
        'medication': medication
    })


@login_required
@role_required('mother')
def medication_delete(request, pk):
    """Delete a medication record."""
    medication = get_object_or_404(Medication, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        medication.delete()
        messages.success(request, 'Medication removed successfully.')
        return redirect('users:medication_list')
    
    return render(request, 'users/medication_confirm_delete.html', {'medication': medication})


# Health Goal Views

@login_required
@role_required('mother')
def health_goal_list(request):
    """List all health goals."""
    goals = HealthGoal.objects.filter(mother=request.user).order_by('-created_at')
    return render(request, 'users/health_goal_list.html', {'goals': goals})


@login_required
@role_required('mother')
def health_goal_create(request):
    """Create a new health goal."""
    if request.method == 'POST':
        form = HealthGoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.mother = request.user
            goal.save()
            messages.success(request, 'Health goal created successfully.')
            return redirect('users:health_goal_list')
    else:
        form = HealthGoalForm()
    
    return render(request, 'users/health_goal_form.html', {'form': form, 'title': 'Create Health Goal'})


@login_required
@role_required('mother')
def health_goal_update(request, pk):
    """Update an existing health goal."""
    goal = get_object_or_404(HealthGoal, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        form = HealthGoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Health goal updated successfully.')
            return redirect('users:health_goal_list')
    else:
        form = HealthGoalForm(instance=goal)
    
    return render(request, 'users/health_goal_form.html', {
        'form': form, 
        'title': 'Edit Health Goal',
        'goal': goal
    })


@login_required
@role_required('mother')
def health_goal_delete(request, pk):
    """Delete a health goal."""
    goal = get_object_or_404(HealthGoal, pk=pk, mother=request.user)
    
    if request.method == 'POST':
        goal.delete()
        messages.success(request, 'Health goal deleted successfully.')
        return redirect('users:health_goal_list')
    
    return render(request, 'users/health_goal_confirm_delete.html', {'goal': goal})


# Analytics and Trends Views

@login_required
@role_required('mother')
def health_analytics(request):
    """Show health analytics and trends."""
    # Get date range for analysis (last 30 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # Get health data for the period
    health_data = HealthData.objects.filter(
        mother=request.user,
        date__range=[start_date, end_date]
    ).order_by('date')
    
    # Get symptoms for the period
    symptoms = SymptomLog.objects.filter(
        mother=request.user,
        date__range=[start_date, end_date]
    ).order_by('date')
    
    # Calculate trends
    weight_trend = health_data.values('date', 'weight').exclude(weight__isnull=True)
    blood_pressure_trend = health_data.values('date', 'blood_pressure_systolic', 'blood_pressure_diastolic').exclude(
        blood_pressure_systolic__isnull=True, blood_pressure_diastolic__isnull=True
    )
    
    # Symptom frequency analysis
    symptom_frequency = symptoms.values('symptom_name').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    # Severity analysis
    severity_distribution = symptoms.values('severity').annotate(
        count=Count('id')
    ).order_by('severity')
    
    context = {
        'health_data': health_data,
        'symptoms': symptoms,
        'weight_trend': list(weight_trend),
        'blood_pressure_trend': list(blood_pressure_trend),
        'symptom_frequency': symptom_frequency,
        'severity_distribution': severity_distribution,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'users/health_analytics.html', context)


@login_required
@role_required('mother')
def symptom_analysis(request):
    """Detailed symptom analysis."""
    # Get all symptoms
    symptoms = SymptomLog.objects.filter(mother=request.user).order_by('-date')
    
    # Category analysis
    category_analysis = symptoms.values('category').annotate(
        count=Count('id'),
        avg_severity=Avg('severity')
    ).order_by('-count')
    
    # Monthly trend
    monthly_trend = symptoms.extra(
        select={'month': "EXTRACT(month FROM date)"}
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    # Most common symptoms
    common_symptoms = symptoms.values('symptom_name').annotate(
        count=Count('id')
    ).order_by('-count')[:15]
    
    # Symptoms requiring attention
    attention_symptoms = symptoms.filter(requires_attention=True).order_by('-date')
    
    context = {
        'symptoms': symptoms,
        'category_analysis': category_analysis,
        'monthly_trend': monthly_trend,
        'common_symptoms': common_symptoms,
        'attention_symptoms': attention_symptoms,
    }
    
    return render(request, 'users/symptom_analysis.html', context)


# API Views for AJAX requests

@login_required
@role_required('mother')
def health_data_chart_data(request):
    """Return health data for charts."""
    metric = request.GET.get('metric', 'weight')
    days = int(request.GET.get('days', 30))
    
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=days)
    
    health_data = HealthData.objects.filter(
        mother=request.user,
        date__range=[start_date, end_date]
    ).order_by('date')
    
    if metric == 'weight':
        data = list(health_data.values('date', 'weight').exclude(weight__isnull=True))
    elif metric == 'blood_pressure':
        data = list(health_data.values('date', 'blood_pressure_systolic', 'blood_pressure_diastolic').exclude(
            blood_pressure_systolic__isnull=True, blood_pressure_diastolic__isnull=True
        ))
    elif metric == 'heart_rate':
        data = list(health_data.values('date', 'heart_rate').exclude(heart_rate__isnull=True))
    else:
        data = []
    
    return JsonResponse({'data': data})


@login_required
@role_required('mother')
def symptom_chart_data(request):
    """Return symptom data for charts."""
    chart_type = request.GET.get('type', 'frequency')
    
    if chart_type == 'frequency':
        data = list(SymptomLog.objects.filter(mother=request.user).values('symptom_name').annotate(
            count=Count('id')
        ).order_by('-count')[:10])
    elif chart_type == 'severity':
        data = list(SymptomLog.objects.filter(mother=request.user).values('severity').annotate(
            count=Count('id')
        ).order_by('severity'))
    elif chart_type == 'category':
        data = list(SymptomLog.objects.filter(mother=request.user).values('category').annotate(
            count=Count('id')
        ).order_by('-count'))
    else:
        data = []
    
    return JsonResponse({'data': data})
