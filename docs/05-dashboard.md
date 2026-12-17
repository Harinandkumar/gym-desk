# 5. Dashboard and reminders

Files: `gym/dashboard.py`, `gym/{models,views,urls,tests}.py`, `gym/migrations/0005*.py`, `templates/gym/{dashboard,fee_reminders,expiry_reminders}.html`, `static/gym/{main.css,app.js}`.

Run `python manage.py migrate` and `python manage.py test gym.tests.DashboardTests`. Create one paid example, one overdue example and a membership expiring within seven days. Compare dashboard collections to posted payments, and verify that an alert dismissal hides only the summary for this owner and day. Lists recalculate when the dashboard is opened. Due-today and overdue are based on fee due date and positive balance; upcoming means the following seven calendar days. Active and expired count people, not memberships. Browser permission is optional, may require HTTPS or an installed app on some devices, and is only checked while the dashboard is open. Browser alerts omit personal and financial details. There is no background push, SMS or WhatsApp integration.
