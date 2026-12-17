import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from gym.models import Member, Membership, MembershipPlan, Payment
from gym.services import membership_end

NAMES = (
    'Aarav Sharma', 'Ananya Iyer', 'Vivaan Mehta', 'Ishita Rao', 'Aditya Singh', 'Kavya Nair',
    'Arjun Verma', 'Aditi Kulkarni', 'Rohan Desai', 'Diya Patel', 'Kabir Khan', 'Meera Joshi',
    'Dhruv Shah', 'Saanvi Reddy', 'Vihaan Gupta', 'Nisha Menon', 'Kunal Saxena', 'Riya Kapoor',
    'Siddharth Das', 'Sneha Banerjee', 'Varun Malhotra', 'Neha Sinha', 'Rahul Yadav', 'Ira Bhat',
    'Pranav Mishra', 'Pooja Chauhan', 'Samar Chatterjee', 'Tanya Bose', 'Dev Shetty', 'Shreya Pawar',
    'Abhinav Pandey', 'Maya Pillai', 'Omkar Jadhav', 'Priya Agarwal', 'Zoya Ali', 'Harsh Dubey',
)
ADDRESSES = ('Demo Sector A, Patna, Bihar', 'Demo Cross Road, Bengaluru, Karnataka', 'Demo Heights, Pune, Maharashtra', 'Demo Block B, Lucknow, Uttar Pradesh', 'Demo Layout West, Hyderabad, Telangana', 'Demo Colony East, Jaipur, Rajasthan')
PLANS = (1, 3, 6, 12)
BASE_FEE = {1: 1500, 3: 3950, 6: 7200, 12: 13200}


class Command(BaseCommand):
    help = 'Seed an isolated sample workspace with 36 fictional members and payment history.'

    def add_arguments(self, parser):
        parser.add_argument('--owner', required=True, help='An existing staff username to attribute sample payments to.')

    @transaction.atomic
    def handle(self, *args, owner, **options):
        actor = get_user_model().objects.filter(username=owner, is_staff=True, is_active=True).first()
        if not actor:
            raise CommandError('Choose an active staff account for the demo payment journal.')
        if Member.objects.filter(is_demo=True).exists():
            self.stdout.write('Demo workspace already exists; no records added.')
            return
        today = timezone.localdate()
        plans = {p.months: p for p in MembershipPlan.objects.all()}

        def term(member, months, start, due, amount):
            return Membership.objects.create(member=member, plan=plans[months], start_on=start, end_on=membership_end(start, months), fee_due_on=due, fee=Decimal(amount))

        def collect(period, i, day, amount, suffix):
            method = (Payment.Method.CASH, Payment.Method.UPI, Payment.Method.BANK)[i % 3]
            Payment.objects.create(membership=period, amount=Decimal(amount), paid_on=day, method=method, reference=f'DEMO-{i+1:04}-{suffix}', request_key=uuid.uuid4(), posted_by=actor)

        for i, name in enumerate(NAMES):
            months = PLANS[i % len(PLANS)]
            if i < 14:
                start = today - timedelta(days=(i % 7) + 1)
            else:
                desired = today + timedelta(days=(i % 6) + 1 if i < 24 else -(i % 22) - 2)
                nominal = months * 30
                candidates = [desired - timedelta(days=n) for n in range(nominal-8, nominal+10)]
                start = min(candidates, key=lambda x: abs((membership_end(x, months) - desired).days))
            fee = BASE_FEE[months] + (i % 4) * 50
            due_offset = (-8, 0, 2, 5, 10, 18, -3, 0, 3, 6, 12, 21)[i % 12]
            due = today + timedelta(days=due_offset) if i < 24 else min(today-timedelta(days=3), start+timedelta(days=7))
            member = Member.objects.create(
                code=f'DEMO-{i+1:04}', name=name, phone=f'+91000000{i+1:04}', address=ADDRESSES[i % len(ADDRESSES)],
                age=19 + (i * 7) % 39, is_demo=True, registered_on=min(start, today-timedelta(days=112)) if i < 12 else start,
            )
            period = term(member, months, start, due, fee)
            if i % 5 != 4:
                collected = fee if i % 5 in (0,3) else fee * 2 // 5
                paid_on = today if i < 8 else min(today, start + timedelta(days=(i % 9) + 1))
                collect(period, i, paid_on, collected, 'CURRENT')
            if i < 12:
                for k, days_ago in enumerate((105, 72, 39), 1):
                    old_start = today - timedelta(days=days_ago)
                    old = term(member, 1, old_start, old_start, 1150 + (i % 4) * 100)
                    collect(old, i, old_start, old.fee, f'PAST{k}')
        self.stdout.write(self.style.SUCCESS(f'Seeded {len(NAMES)} demo members. Live member records were not changed.'))
