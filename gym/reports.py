from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.utils import timezone

from .models import Member, Membership, Payment


REPORTS = {
    'daily': 'Daily payment report', 'monthly': 'Monthly revenue report', 'yearly': 'Yearly revenue report',
    'pending': 'Pending payment report', 'registrations': 'Member registration report', 'expiry': 'Membership expiry report',
}


def report_data(kind, day, start, end, *, demo=False):
    total = None
    currency = False
    valid = Payment.objects.filter(voided_at__isnull=True, membership__member__is_demo=demo)
    if kind == 'daily':
        headers = ['Receipt', 'Member', 'Member ID', 'Payment date', 'Method', 'Reference', 'Amount (INR)']
        rows = [(p.receipt_number, p.membership.member.name, p.membership.member.code, p.paid_on, p.get_method_display(), p.reference, p.amount) for p in valid.filter(paid_on=day).select_related('membership__member')]
        total, currency = sum((r[-1] for r in rows), Decimal('0')), True
    elif kind in ('monthly', 'yearly'):
        month_mode = kind == 'monthly'
        first = day.replace(day=1) if month_mode else day.replace(month=1, day=1)
        payments = valid.filter(paid_on__gte=first, paid_on__month=day.month, paid_on__year=day.year) if month_mode else valid.filter(paid_on__year=day.year)
        headers = ['Day' if month_mode else 'Month', 'Payments', 'Amount (INR)']
        counts = defaultdict(int)
        values = defaultdict(Decimal)
        for paid_on, amount in payments.order_by('paid_on').values_list('paid_on', 'amount'):
            label = paid_on if month_mode else paid_on.strftime('%Y-%m')
            counts[label] += 1
            values[label] += amount
        rows = [(label, counts[label], values[label]) for label in counts]
        total, currency = sum(values.values(), Decimal('0')), True
    elif kind == 'pending':
        headers = ['Member', 'Member ID', 'Mobile', 'Plan', 'Due date', 'Days late', 'Fee (INR)', 'Paid (INR)', 'Balance (INR)']
        today = timezone.localdate()
        items = Membership.ledger.with_balances().filter(balance_total__gt=0, member__is_demo=demo).select_related('member', 'plan').order_by('fee_due_on', 'pk')
        rows = [(r.member.name, r.member.code, r.member.phone, str(r.plan), r.fee_due_on, max(0, (today-r.fee_due_on).days), r.fee, r.paid_total, r.balance_total) for r in items]
        total, currency = sum((r[-1] for r in rows), Decimal('0')), True
    elif kind == 'registrations':
        headers = ['Member ID', 'Member', 'Mobile', 'Registered on']
        rows = list(Member.objects.filter(registered_on__range=(start, end), is_demo=demo).order_by('registered_on', 'pk').values_list('code', 'name', 'phone', 'registered_on'))
        total = len(rows)
    else:
        headers = ['Member', 'Member ID', 'Mobile', 'Plan', 'Expiry date', 'Status']
        items = Membership.objects.filter(end_on__range=(start, end), member__is_demo=demo).select_related('member', 'plan').order_by('end_on', 'pk')
        rows = [(r.member.name, r.member.code, r.member.phone, str(r.plan), r.end_on, r.status) for r in items]
        total = len(rows)
    return headers, rows, total, currency


def csv_value(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    if isinstance(value, Decimal):
        return f'{value:.2f}'
    return value
