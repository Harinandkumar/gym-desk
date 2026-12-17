import uuid

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


def member_code():
    return f'GYM-{uuid.uuid4().hex[:12].upper()}'


class Member(models.Model):
    class Gender(models.TextChoices):
        WOMAN = 'woman', 'Woman'
        MAN = 'man', 'Man'
        OTHER = 'other', 'Other'
        PRIVATE = 'private', 'Prefer not to say'

    code = models.CharField(max_length=16, default=member_code, unique=True, editable=False)
    name = models.CharField(max_length=100, db_index=True)
    is_demo = models.BooleanField(default=False, db_index=True, editable=False)
    name_key = models.CharField(max_length=200, editable=False)
    phone = models.CharField(max_length=16, db_index=True, validators=[RegexValidator(r'^\+[1-9][0-9]{7,14}$', 'Enter a valid phone number.')])
    address = models.TextField(max_length=400, blank=True)
    age = models.PositiveSmallIntegerField(blank=True, null=True, validators=[MinValueValidator(1), MaxValueValidator(120)])
    gender = models.CharField(max_length=7, choices=Gender.choices, blank=True)
    registered_on = models.DateField(default=timezone.localdate, db_index=True)

    class Meta:
        ordering = ['name', 'pk']
        constraints = [models.UniqueConstraint(fields=['name_key', 'phone', 'is_demo'], name='gym_unique_name_phone_dataset')]

    def save(self, *args, **kwargs):
        self.name = ' '.join(self.name.split())
        self.name_key = self.name.casefold()
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields']) | {'name_key'}
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} ({self.code})'


class MembershipPlan(models.Model):
    label = models.CharField(max_length=30, unique=True)
    months = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        ordering = ['months']
        constraints = [models.CheckConstraint(condition=models.Q(months__in=[1, 3, 6, 12]), name='gym_valid_plan_term')]

    def __str__(self):
        return self.label


class Membership(models.Model):
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name='memberships')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT, related_name='memberships')
    start_on = models.DateField()
    end_on = models.DateField(db_index=True)
    fee_due_on = models.DateField(db_index=True)
    fee = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ['-start_on', '-pk']
        indexes = [models.Index(fields=['member', 'start_on', 'end_on'], name='gym_member_period_idx')]
        constraints = [
            models.CheckConstraint(condition=models.Q(end_on__gte=models.F('start_on')), name='gym_valid_period'),
            models.CheckConstraint(condition=models.Q(fee__gte=0), name='gym_nonnegative_fee'),
        ]

    @property
    def status(self):
        today = timezone.localdate()
        if self.start_on > today:
            return 'Scheduled'
        return 'Expired' if self.end_on < today else 'Active'


from django.conf import settings
from decimal import Decimal
from django.db.models import Sum, Value
from django.db.models.functions import Coalesce, Round


class ActiveBalances(models.QuerySet):
    def with_balances(self):
        return self.annotate(paid_total=Coalesce(Sum('payments__amount', filter=models.Q(payments__voided_at__isnull=True)), Value(Decimal('0'), output_field=models.DecimalField()))).annotate(balance_total=Round(models.F('fee') - models.F('paid_total'), precision=2))


Membership.add_to_class('ledger', ActiveBalances.as_manager())


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        UPI = 'upi', 'UPI'
        BANK = 'bank', 'Bank transfer'

    membership = models.ForeignKey(Membership, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    paid_on = models.DateField(default=timezone.localdate, db_index=True)
    method = models.CharField(max_length=4, choices=Method.choices)
    reference = models.CharField(max_length=60, blank=True)
    request_key = models.UUIDField(unique=True, editable=False)
    receipt = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='gym_payments')
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True)
    voided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='gym_voids')
    void_reason = models.CharField(max_length=220, blank=True)

    class Meta:
        ordering = ['-paid_on', '-pk']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='gym_positive_payment'),
            models.UniqueConstraint(fields=['method', 'reference'], condition=models.Q(voided_at__isnull=True) & ~models.Q(reference=''), name='gym_unique_payment_reference'),
            models.UniqueConstraint(fields=['membership', 'paid_on', 'amount', 'method'], condition=models.Q(voided_at__isnull=True, reference=''), name='gym_unique_unreferenced_payment'),
            models.CheckConstraint(condition=models.Q(method='cash') | ~models.Q(reference=''), name='gym_electronic_reference_required'),
        ]

    @property
    def receipt_number(self):
        return 'GD-' + str(self.receipt).upper()


class Notification(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='gym_notifications')
    day = models.DateField()
    dismissed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner', 'day'], name='gym_unique_daily_dismissal')]
