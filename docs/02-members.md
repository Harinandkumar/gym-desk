# 2. Member records

Files: `gym/models.py`, `gym/forms.py`, `gym/views.py`, `gym/urls.py`, `gym/tests.py`, `gym/migrations/0001_initial.py`, and `templates/gym/{form,members,member,pagination}.html`.

Run `python manage.py migrate` and `python manage.py test gym.tests.MemberTests`. Open Members, add and edit a synthetic member, then search by name, mobile and ID. The same normalized name and phone cannot be recorded twice; different family members can share a phone. India is the default for 10-digit input. Other phone numbers require a country code. The app does not verify ownership of a number. Membership and balance filters follow in modules 3 and 4.
