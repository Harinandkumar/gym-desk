import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Create the first owner from protected deployment environment variables. Never resets a password.'

    def handle(self, *args, **options):
        username = os.environ.get('GYM_BOOTSTRAP_OWNER')
        password = os.environ.get('GYM_BOOTSTRAP_PASSWORD')
        if not username and not password:
            return
        if not username or not password:
            raise CommandError('Set both owner bootstrap variables or neither.')
        user_model = get_user_model()
        if user_model.objects.filter(is_superuser=True).exists():
            return
        if user_model.objects.filter(username=username).exists():
            raise CommandError('The bootstrap name already exists and will not be promoted.')
        try:
            validate_password(password, user_model(username=username))
        except Exception as error:
            raise CommandError('The supplied initial password failed validation.') from error
        user_model.objects.create_superuser(username=username, password=password)
        self.stdout.write('Initial owner created.')
