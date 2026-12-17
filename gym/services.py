import calendar
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Member, Membership


def membership_end(start, months):
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    month += 1
    if year > 9999:
        raise ValidationError('Choose an earlier start date.')
    last_day = calendar.monthrange(year, month)[1]
    if start.day > last_day:
        return start.replace(year=year, month=month, day=last_day)
    return start.replace(year=year, month=month) - timedelta(days=1)


@transaction.atomic
def add_membership(member, *, plan, start_on, fee_due_on, fee):
    Member.objects.select_for_update().get(pk=member.pk)
    end_on = membership_end(start_on, plan.months)
    if Membership.objects.filter(member=member, start_on__lte=end_on, end_on__gte=start_on).exists():
        raise ValidationError('Those dates overlap an existing membership. Choose a different start date.')
    return Membership.objects.create(member=member, plan=plan, start_on=start_on, end_on=end_on, fee_due_on=fee_due_on, fee=fee)


from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from .models import Payment


@transaction.atomic
def post_payment(membership, *, actor, amount, paid_on, method, reference, request_key):
    membership = Membership.objects.select_for_update().get(pk=membership.pk)
    replay = Payment.objects.filter(request_key=request_key).first()
    if replay:
        if (replay.membership_id, replay.amount, replay.paid_on, replay.method, replay.reference) == (membership.pk, amount, paid_on, method, reference):
            return replay, False
        raise ValidationError('This form was already used. Reopen Record payment to make a new entry.')
    posted = membership.payments.filter(voided_at__isnull=True)
    if reference and Payment.objects.filter(method=method, reference=reference, voided_at__isnull=True).exists():
        raise ValidationError('A posted payment already uses this reference.')
    if not reference and posted.filter(paid_on=paid_on, amount=amount, method=method, reference='').exists():
        raise ValidationError('An identical cash payment is already recorded. If this is a separate payment, enter its own unique cash reference.')
    paid = posted.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    if amount <= 0 or amount > membership.fee - paid.quantize(Decimal('0.01')):
        raise ValidationError('Enter a positive amount no greater than the outstanding balance.')
    return Payment.objects.create(membership=membership, amount=amount, paid_on=paid_on, method=method, reference=reference, request_key=request_key, posted_by=actor), True


@transaction.atomic
def void_payment(payment, *, actor, reason):
    Membership.objects.select_for_update().get(pk=payment.membership_id)
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.voided_at:
        return False
    payment.voided_at, payment.void_reason, payment.voided_by = timezone.now(), reason, actor
    payment.save(update_fields=['voided_at', 'void_reason', 'voided_by'])
    return True
