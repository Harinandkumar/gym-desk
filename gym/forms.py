import re

from django import forms
from django.utils import timezone

from .models import Member


class DateInput(forms.DateInput):
    input_type = 'date'


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['name', 'phone', 'address', 'age', 'gender', 'registered_on']
        labels = {'phone': 'Mobile number', 'registered_on': 'Registration date'}
        help_texts = {'phone': 'Enter a 10-digit Indian number or include the international country code.'}
        widgets = {'phone': forms.TextInput(attrs={'inputmode': 'tel'}), 'address': forms.Textarea(attrs={'rows': 3}), 'registered_on': DateInput(format='%Y-%m-%d')}

    def clean_name(self):
        name = ' '.join(self.cleaned_data['name'].split())
        if not name:
            raise forms.ValidationError('Enter a name.')
        return name

    def clean_phone(self):
        phone = re.sub(r'[\s().-]+', '', self.cleaned_data['phone'])
        if re.fullmatch(r'[0-9]{10}', phone):
            phone = '+91' + phone
        if not re.fullmatch(r'\+[1-9][0-9]{7,14}', phone):
            raise forms.ValidationError('Enter a valid phone number with country code, or 10 Indian digits.')
        return phone

    def clean_registered_on(self):
        registered_on = self.cleaned_data['registered_on']
        if registered_on > timezone.localdate():
            raise forms.ValidationError('Registration date cannot be in the future.')
        return registered_on

    def clean(self):
        data = super().clean()
        if data.get('name') and data.get('phone') and Member.objects.filter(name_key=data['name'].casefold(), phone=data['phone']).exclude(pk=self.instance.pk).exists():
            self.add_error('phone', 'A member with this name and number already exists.')
        return data


from .models import Membership


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ['plan', 'start_on', 'fee', 'fee_due_on']
        labels = {'start_on': 'Start date', 'fee_due_on': 'Payment due date', 'fee': 'Agreed membership fee (₹)'}
        widgets = {field: DateInput(format='%Y-%m-%d') for field in ('start_on', 'fee_due_on')}
