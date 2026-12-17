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
