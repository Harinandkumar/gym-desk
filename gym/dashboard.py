from datetime import timedelta
from decimal import Decimal

from django.db.models import OuterRef, Subquery, Sum
from django.utils import timezone

from .models import Member, Membership, Notification, Payment


def dashboard_data(owner, *, demo=False):
    today = timezone.localdate()
    horizon = today + timedelta(days=7)
    periods = Membership.objects.filter(member__is_demo=demo)
    active = periods.filter(start_on__lte=today, end_on__gte=today)
    active_members = active.order_by().values('member_id').distinct()
    expired_members = periods.filter(end_on__lt=today).exclude(member_id__in=active_members).order_by().values('member_id').distinct()
    latest = periods.filter(member_id=OuterRef('member_id'), end_on__lt=today).order_by('-end_on', '-pk').values('pk')[:1]
    expired = periods.filter(member_id__in=expired_members, pk=Subquery(latest)).select_related('member', 'plan').order_by('-end_on')
    pending = Membership.ledger.with_balances().filter(balance_total__gt=0, member__is_demo=demo).select_related('member', 'plan').order_by('fee_due_on', 'pk')
    overdue, due_today, upcoming, later, balances = [], [], [], [], []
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
        else:
            later.append(row)
    valid_payments = Payment.objects.filter(voided_at__isnull=True, membership__member__is_demo=demo)
    expiring = list(active.filter(end_on__lte=horizon).select_related('member', 'plan').order_by('end_on', 'pk'))
    metrics = [
        ('Registered members', Member.objects.filter(is_demo=demo).count(), False),
        ('Active members', active_members.count(), False),
        ('Expired members', expired_members.count(), False),
        ('Members with dues', len(pending_members), False),
        ('Collected today', valid_payments.filter(paid_on=today).aggregate(total=Sum('amount'))['total'] or Decimal('0'), True),
        ('Collected this month', valid_payments.filter(paid_on__gte=today.replace(day=1), paid_on__lte=today).aggregate(total=Sum('amount'))['total'] or Decimal('0'), True),
    ]
    return {
        'today': today, 'metrics': metrics, 'due_today': due_today, 'overdue': overdue, 'upcoming': upcoming, 'later': later, 'upcoming_count': len(upcoming) + len(later), 'balances': balances, 'expiring': expiring, 'expired': expired,
        'alert_count': len(overdue) + len(due_today) + len(expiring),
        'alert_dismissed': demo or Notification.objects.filter(owner=owner, day=today).exists(),
    }
