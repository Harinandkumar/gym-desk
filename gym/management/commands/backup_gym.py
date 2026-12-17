import os
from pathlib import Path
import sqlite3

from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Create a consistent local SQLite backup at a new path (includes private records).'

    def add_arguments(self, parser):
        parser.add_argument('destination', type=Path)

    def handle(self, *args, destination, **options):
        if connection.vendor != 'sqlite':
            raise CommandError('Use a PostgreSQL backup tool for PostgreSQL. See docs/06-reports-backup.md.')
        db = Path(connection.settings_dict['NAME']).resolve()
        target = destination.expanduser().resolve()
        if not db.is_file():
            raise CommandError('SQLite database file is missing. Run migrations first.')
        try:
            fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except OSError as error:
            raise CommandError(f'Could not create a new backup file: {error}') from error
        os.close(fd)
        source = output = None
        try:
            source = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
            output = sqlite3.connect(target)
            source.backup(output)
            if output.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise sqlite3.DatabaseError('Backup failed integrity check')
        except sqlite3.Error as error:
            target.unlink(missing_ok=True)
            raise CommandError(str(error)) from error
        finally:
            if source:
                source.close()
            if output:
                output.close()
        self.stdout.write(self.style.SUCCESS(f'Saved private backup at {target}'))
