# Demo workspace and upcoming payments

On the owner dashboard, choose **Open demo workspace** to see the fictional directory, memberships, dashboard, receipts and reports. Use **Back to live data** to return to actual records. No model from one workspace can be opened or written from the other workspace. The demo tab does not send browser alerts. CSV filenames and printed demo receipts are marked separately.

Upcoming payments shows unpaid balances due after today, grouped into the next seven days and later. Today's dues and overdue balances have their own lists. Fully paid terms are excluded. The separate expiry reminder still has a seven-day window.

Seed this preview once with `python manage.py seed_gym_demo --owner YOUR_STAFF_USERNAME`. The command adds 36 fictional Indian-name members with non-dialable placeholder mobile numbers and fictional locality addresses. It leaves existing rows alone and won't duplicate an existing demo. From a trusted terminal connected to the intended database, remove only demo members, terms and payments with `python manage.py purge_gym_demo --confirm`. Do not put your database credentials on the command line or in a repository. See the production and backups guides before operating on a live database.
