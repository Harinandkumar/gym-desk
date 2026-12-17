# 3. Membership plans and renewals

Files: `gym/{models,forms,services,views,urls,tests}.py`, `gym/migrations/0002*.py`, `gym/migrations/0003*.py`, `templates/gym/{member,members,form}.html`.

Run `python manage.py migrate` to seed Monthly, 3 Months, 6 Months and Yearly, then `python manage.py test gym.tests.MembershipTests`. From a member profile, add a term. Enter the agreed fee and the date the payment is due; the app does not invent gym prices. End dates are inclusive: Jan 15 for a month runs through Feb 14; Jan 31 for a month ends on the last day of February. Renewals create new terms, and overlapping terms are rejected. The owner can edit the suggested start date before saving.
