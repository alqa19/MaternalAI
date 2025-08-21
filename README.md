# MaternalAI

A Django web application for maternal health and AI-powered insights.

## Project Setup

This project uses Django with SQLite database and runs in a Python virtual environment.

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

### Installation

1. **Clone or navigate to the project directory**
   ```bash
   cd "path/to/Gen AI 2"
   ```

2. **Create and activate virtual environment**
   ```bash
   # Create virtual environment
   py -m venv MaternalAI_env
   
   # Activate virtual environment (Windows PowerShell)
   MaternalAI_env\Scripts\Activate.ps1
   
   # Or activate using the Python executable directly
   MaternalAI_env\Scripts\python.exe
   ```

3. **Install dependencies**
   ```bash
   # Using the virtual environment's pip
   MaternalAI_env\Scripts\python.exe -m pip install -r requirements.txt
   
   # Or install Django directly
   MaternalAI_env\Scripts\python.exe -m pip install django
   ```

4. **Run database migrations**
   ```bash
   MaternalAI_env\Scripts\python.exe manage.py migrate
   ```

5. **Create a superuser (optional)**
   ```bash
   MaternalAI_env\Scripts\python.exe manage.py createsuperuser
   ```

6. **Run the development server**
   ```bash
   MaternalAI_env\Scripts\python.exe manage.py runserver
   ```

7. **Access the application**
   Open your browser and navigate to: http://127.0.0.1:8000/

## Project Structure

```
MaternalAI/
├── MaternalAI/          # Main project directory
│   ├── __init__.py
│   ├── settings.py      # Django settings
│   ├── urls.py          # Main URL configuration
│   ├── wsgi.py          # WSGI configuration
│   └── asgi.py          # ASGI configuration
├── MaternalAI_env/      # Python virtual environment
├── manage.py            # Django management script
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Database

This project uses SQLite as the default database, which is configured in `MaternalAI/settings.py`. The database file will be created automatically when you run migrations.

## Development

- **Virtual Environment**: Always use the virtual environment (`MaternalAI_env`) for development
- **Database**: SQLite is used for development and testing
- **Django Version**: 5.2.5

## Next Steps

1. Create Django apps for specific features
2. Design database models
3. Create views and templates
4. Implement maternal health AI features
5. Add authentication and user management
6. Configure production settings

## PHM Assignment and Onboarding

- Profiles have roles: mother or healthcare provider (PHM). Mothers can be auto-assigned to providers by matching `area_code` and balancing by the fewest assignments.
- New users are guided through onboarding to set `full_name`, `area_code`, and pregnancy details. Onboarding auto-computes EDD/GA and can auto-assign a provider.

### Management commands

Run these with the project virtualenv Python:

```bash
MaternalAI_env\Scripts\python.exe manage.py auto_assign_providers
MaternalAI_env\Scripts\python.exe manage.py auto_assign_providers --dry-run

MaternalAI_env\Scripts\python.exe manage.py import_area_codes samples\area_codes_sample.csv
MaternalAI_env\Scripts\python.exe manage.py import_area_codes samples\area_codes_sample.csv --auto-assign
```

CSV format for `import_area_codes`:

```csv
username,area_code
alice,mumbai-01
betty,nyc-05
charlie,la-03
```

## Troubleshooting

If you encounter issues with the virtual environment activation, you can always use the Python executable directly:
```bash
MaternalAI_env\Scripts\python.exe manage.py [command]
```
