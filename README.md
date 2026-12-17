# Gym Desk

A single-gym owner workspace for members, membership terms, payment records, receipts, reminders and reports. Built with Django, HTML, responsive CSS and vanilla JavaScript. SQLite is used locally and PostgreSQL is supported for hosting. No paid API, no payment gateway and no member login are required.

## Run locally

Use Python 3.10 or newer (a currently supported Python release is recommended).

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open `http://127.0.0.1:8000/` and sign in with the account you created. There is no default password and no sample member data in the archive. `runserver` is for your own local browser, not for public hosting.

## Use the app

1. Add a member from the dashboard. A unique member ID is assigned automatically.
2. Open their profile to add a membership. Choose a term and enter the agreed fee and payment due date.
3. Record a payment only after receiving the money. Open the generated receipt to print or save as PDF. Transactions are not processed by the site.
4. On the dashboard, review fees due today, overdue, pending, and memberships expiring in seven days. Use **Renew** to add a new term without resetting old balances or history.
5. Print or export reports as needed. Store database backups separately and test restore before relying on one.

Financial corrections use a reasoned **Void entry** rather than deleting payments. Existing membership terms are not edited in this version. Mobile install and device notifications vary by browser. Dashboard lists work without device permission. Attendance, trainers, workouts and diet are outside the app.

## Source map and module checkpoints

- `config/`: Django settings, root routes and server entry points.
- `gym/`: models, views, forms, payment and membership services, dashboard and reports, migrations, backup command and tests.
- `templates/`: server-rendered screens, receipts, reports and service worker.
- `static/gym/`: design and browser assets. No external frontend CDN.
- `docs/`: [Authentication](docs/01-auth.md), [Members](docs/02-members.md), [Memberships](docs/03-memberships.md), [Payments](docs/04-payments.md), [Dashboard](docs/05-dashboard.md), [Reports and backup](docs/06-reports-backup.md), [Mobile and PWA](docs/07-mobile-pwa.md), [Hosting](docs/08-production.md), [Demo workspace](docs/09-demo-workspace.md).

Relationships: Django User → posted/voided Payments and daily Notification dismissals; Member → Membership ← MembershipPlan; Membership → Payment. Fee balance is derived from posted, non-voided payments.

```sh
python manage.py check
python manage.py makemigrations --check
python manage.py test
```

Before real use, replace demo experimentation with a new private database, use a strong owner password, keep backups outside the source directory, and check hosting and access settings in the production guide.
