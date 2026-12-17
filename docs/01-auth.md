# 1. Owner sign-in and dashboard shell

Files: `manage.py`, `config/settings.py`, `config/urls.py`, `gym/views.py`, `gym/urls.py`, `gym/tests.py`, `templates/base.html`, `templates/registration/login.html`, `templates/gym/dashboard.html`, `static/gym/main.css`.

Use Python 3.10+. Create and activate a virtual environment, run `pip install -r requirements.txt`, `python manage.py migrate`, `python manage.py createsuperuser`, then `python manage.py runserver`. Open http://127.0.0.1:8000/. There is no public sign-up. The owner account is the Django superuser you create interactively. Normal users cannot sign in to this workspace.

Run `python manage.py check` and `python manage.py test gym.tests.AuthTests`. Manually verify sign-in and sign-out, including that reloading the dashboard after sign-out returns to sign-in.
