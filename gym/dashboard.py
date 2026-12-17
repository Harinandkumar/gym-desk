from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from .models import Member, Membership, Notification, Payment


def dashboard_data(owner):
    today = timezone.localdate()
    horizon = today + timedelta(days=7)
    active = Membership.objects.filter(start_on__lte=today, end_on__gte=today)
    active_members = active.order_by().values('member_id').distinct()
    expired_members = Membership.objects.filter(end_on__lt=today).exclude(member_id__in=active_members).order_by().values('member_id').distinct()
    expired = Membership.objects.filter(pk__in=Membership.objects.filter(member_id__in=expired_members, end_on__lt=today).order_by('member_id', '-end_on').values('pk')).select_related('member', 'plan').order_by('-end_on')
    # Only the latest expired term per member is shown for renewal.
    latest_expired = {}
    for row in expired:
        latest_expired.setdefault(row.member_id, row)
    pending = Membership.ledger.with_balances().filter(balance_total__gt=0).select_related('member', 'plan').order_by('fee_due_on', 'pk')
    overdue, due_today, upcoming, balances = [], [], [], []
    pending_members = set()
    for row in pending:
        row.days_overdue = max(0, (today - row.fee_due_on).days)
        balances.append(row)
        pending_members.add(row.member_id)
        if row.fee_due_on < today:
            overdue.append(row)
        elif row.fee_due_on == today:
            due_today.append(row)
        elif row.fee_due_on <= horizon:
            upcoming.append(row)
    valid_payments = Payment.objects.filter(voided_at__isnull=True)
    expiring = list(active.filter(end_on__lte=horizon).select_related('member', 'plan').order_by('end_on', 'pk'))
    metrics = [
        ('Registered members', Member.objects.count(), False),
        ('Active members', active_members.count(), False),
        ('Expired members', expired_members.count(), False),
        ('Members with dues', len(pending_members), False),
        ('Collected today', valid_payments.filter(paid_on=today).aggregate(total=Sum('amount'))['total'] or Decimal('0'), True),
        ('Collected this month', valid_payments.filter(paid_on__gte=today.replace(day=1), paid_on__lte=today).aggregate(total=Sum('amount'))['total'] or Decimal('0'), True),
    ]
    return {
        'today': today, 'metrics': metrics, 'due_today': due_today, 'overdue': overdue, 'upcoming': upcoming, 'balances': balances, 'expiring': expiring, 'expired': latest_expired.values(),
        'alert_count': len(overdue) + len(due_today) + len(expiring),
        'alert_dismissed': Notification.objects.filter(owner=owner, day=today).exists(),
    }
