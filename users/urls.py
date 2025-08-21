from django.urls import path

from . import views


app_name = "users"


urlpatterns = [
    path("", views.UserLoginView.as_view(), name="login"),
    path("login/", views.UserLoginView.as_view(), name="login-page"),
    path("logout/", views.UserLogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("welcome/", views.welcome, name="welcome"),
    path("onboarding/", views.onboarding, name="onboarding"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("provider/reassign/", views.reassign_provider, name="reassign_provider"),
    path("dashboard/mother/", views.mother_dashboard, name="mother_dashboard"),
    path("dashboard/provider/", views.provider_dashboard, name="provider_dashboard"),
    
    # Digital Mother's Book URLs
    path("health-book/", views.health_book_dashboard, name="health_book_dashboard"),
    
    # Health Data URLs
    path("health-data/", views.health_data_list, name="health_data_list"),
    path("health-data/add/", views.health_data_create, name="health_data_create"),
    path("health-data/<int:pk>/edit/", views.health_data_update, name="health_data_update"),
    path("health-data/<int:pk>/delete/", views.health_data_delete, name="health_data_delete"),
    
    # Symptom Log URLs
    path("symptoms/", views.symptom_list, name="symptom_list"),
    path("symptoms/add/", views.symptom_create, name="symptom_create"),
    path("symptoms/<int:pk>/edit/", views.symptom_update, name="symptom_update"),
    path("symptoms/<int:pk>/delete/", views.symptom_delete, name="symptom_delete"),
    
    # Appointment URLs
    path("appointments/", views.appointment_list, name="appointment_list"),
    path("appointments/add/", views.appointment_create, name="appointment_create"),
    path("appointments/<int:pk>/edit/", views.appointment_update, name="appointment_update"),
    path("appointments/<int:pk>/delete/", views.appointment_delete, name="appointment_delete"),
    
    # Medication URLs
    path("medications/", views.medication_list, name="medication_list"),
    path("medications/add/", views.medication_create, name="medication_create"),
    path("medications/<int:pk>/edit/", views.medication_update, name="medication_update"),
    path("medications/<int:pk>/delete/", views.medication_delete, name="medication_delete"),
    
    # Health Goal URLs
    path("goals/", views.health_goal_list, name="health_goal_list"),
    path("goals/add/", views.health_goal_create, name="health_goal_create"),
    path("goals/<int:pk>/edit/", views.health_goal_update, name="health_goal_update"),
    path("goals/<int:pk>/delete/", views.health_goal_delete, name="health_goal_delete"),
    
    # Analytics URLs
    path("analytics/", views.health_analytics, name="health_analytics"),
    path("analytics/symptoms/", views.symptom_analysis, name="symptom_analysis"),
    
    # API URLs for charts
    path("api/health-data-chart/", views.health_data_chart_data, name="health_data_chart_data"),
    path("api/symptom-chart/", views.symptom_chart_data, name="symptom_chart_data"),
]


