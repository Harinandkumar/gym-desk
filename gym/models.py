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
    name_key = models.CharField(max_length=200, editable=False)
    phone = models.CharField(max_length=16, db_index=True, validators=[RegexValidator(r'^\+[1-9][0-9]{7,14}$', 'Enter a valid phone number.')])
    address = models.TextField(max_length=400, blank=True)
    age = models.PositiveSmallIntegerField(blank=True, null=True, validators=[MinValueValidator(1), MaxValueValidator(120)])
    gender = models.CharField(max_length=7, choices=Gender.choices, blank=True)
    registered_on = models.DateField(default=timezone.localdate, db_index=True)

    class Meta:
        ordering = ['name', 'pk']
        constraints = [models.UniqueConstraint(fields=['name_key', 'phone'], name='gym_unique_name_phone')]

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
