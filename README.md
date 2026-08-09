# PureAceOil Django Project

This is a Django project for managing dealers, products, orders, stock, production, notifications, and reports.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Notes

- Admin is available at `http://127.0.0.1:8000/admin`
- Homepage is available at `http://127.0.0.1:8000/`
- Templates are stored in the `templates/` directory
- Use the virtual environment `d:\khanOil\.venv\Scripts\python.exe` when running management commands
