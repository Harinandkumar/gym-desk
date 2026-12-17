from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from gym.models import Member, Membership, Payment


class Command(BaseCommand):
    help = 'Delete the demo workspace only. Live records are excluded by the dataset flag.'

    def add_arguments(self, parser):
        parser.add_argument('--confirm', action='store_true', help='Confirm deletion of demo member, term and payment records.')

    @transaction.atomic
    def handle(self, *args, confirm, **options):
        if not confirm:
            raise CommandError('Nothing removed. Use --confirm to delete demo records only.')
        ids = list(Member.objects.select_for_update().filter(is_demo=True).values_list('pk', flat=True))
        Payment.objects.filter(membership__member_id__in=ids).delete()
        Membership.objects.filter(member_id__in=ids).delete()
        Member.objects.filter(pk__in=ids, is_demo=True).delete()
        self.stdout.write(self.style.SUCCESS(f'Removed {len(ids)} demo members and their terms and payments. No live records were removed.'))
