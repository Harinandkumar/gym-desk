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
