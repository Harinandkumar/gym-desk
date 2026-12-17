# 6. Reports and backups

Files: `gym/{reports,views,forms,urls,tests}.py`, `templates/gym/reports.html`, `gym/management/commands/backup_gym.py`.

Run `python manage.py test gym.tests.ReportsTests`. Access Reports as the owner. Choose Daily, Monthly, Yearly, Pending, Registration or Expiry; set the displayed date controls, then print or export CSV. Monthly and yearly revenue mean amounts actually recorded on payment dates, not contracted fees. Voided entries do not count. CSV is not a database backup.

**SQLite backup**: Run `python manage.py backup_gym /path/to/private/gym-YYYY-MM-DD.sqlite3` to a new file in an existing private directory. It uses SQLite's backup API and checks the result. Keep an encrypted copy separate from the machine. Test by pointing a local instance at a copy using `DATABASE_URL=sqlite:////absolute/path/to/private/copy.sqlite3`, and sign in to compare sample member, payment and balance data. To restore in place, stop all app processes, retain a separate copy of the current database and any WAL/SHM files, then swap in a verified copy with no stale sidecar files. Restart and verify. Do not commit backups.

**PostgreSQL backup**: Set standard libpq connection settings (`PGHOST`, `PGDATABASE`, `PGUSER`, and TLS options; provide credentials through a private provider-supported mechanism). With a compatible version of `pg_dump`, run `pg_dump --format=custom --file=/path/to/private/gym.dump`. Verify with `pg_restore --list /path/to/private/gym.dump`; test it with `pg_restore --no-owner --no-privileges --exit-on-error --dbname=NEW_TEST_DATABASE /path/to/private/gym.dump`. Do not restore into live data until the isolated copy works and a verified live backup exists. Keep export and backup files private; they contain member and payment data.
