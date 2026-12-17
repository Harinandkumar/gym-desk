import re
from decimal import Decimal

from django import forms
from django.utils import timezone

from .models import Member


class DateInput(forms.DateInput):
    input_type = 'date'


class MemberForm(forms.ModelForm):
    phone = forms.CharField(max_length=32, label='Mobile number', widget=forms.TextInput(attrs={'inputmode': 'tel'}), help_text='Enter a 10-digit Indian number or include the international country code.')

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
        if data.get('name') and data.get('phone') and Member.objects.filter(name_key=data['name'].casefold(), phone=data['phone'], is_demo=self.instance.is_demo).exclude(pk=self.instance.pk).exists():
            self.add_error('phone', 'A member with this name and number already exists.')
        return data


from .models import Membership


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ['plan', 'start_on', 'fee', 'fee_due_on']
        labels = {'start_on': 'Start date', 'fee_due_on': 'Payment due date', 'fee': 'Agreed membership fee (₹)'}
        widgets = {field: DateInput(format='%Y-%m-%d') for field in ('start_on', 'fee_due_on')}


from .models import Payment


class PaymentForm(forms.Form):
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"), label='Amount received (₹)')
    paid_on = forms.DateField(label='Payment date', widget=DateInput(format='%Y-%m-%d'))
    method = forms.ChoiceField(choices=Payment.Method.choices)
    reference = forms.CharField(max_length=60, required=False, help_text='Required for UPI and bank transfer. Use a unique cash reference if recording two genuinely separate, equal cash payments on the same day.')
    request_key = forms.UUIDField(widget=forms.HiddenInput)

    def clean_paid_on(self):
        day = self.cleaned_data['paid_on']
        if day > timezone.localdate():
            raise forms.ValidationError('A received payment cannot be dated in the future.')
        return day

    def clean(self):
        data = super().clean()
        ref = data.get('reference', '')
        if ref and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,59}', ref):
            self.add_error('reference', 'Use letters, numbers, dots, dashes, underscores or slashes.')
        elif not ref and data.get('method') in (Payment.Method.UPI, Payment.Method.BANK):
            self.add_error('reference', 'Enter the transfer reference.')
        elif 'reference' in data:
            data['reference'] = ref.upper()
        return data


class VoidPaymentForm(forms.Form):
    reason = forms.CharField(min_length=3, max_length=220, label='Reason for voiding')


class ReportForm(forms.Form):
    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        if kind in ('daily', 'monthly', 'yearly'):
            labels = {'daily': 'Payment date', 'monthly': 'Select any date in the month', 'yearly': 'Select any date in the year'}
            self.fields['day'] = forms.DateField(label=labels[kind], widget=DateInput(format='%Y-%m-%d'))
        if kind in ('registrations', 'expiry'):
            for field, label in [('start', 'From'), ('end', 'To (inclusive)')]:
                self.fields[field] = forms.DateField(label=label, widget=DateInput(format='%Y-%m-%d'))

    def clean(self):
        data = super().clean()
        if data.get('start') and data.get('end') and data['start'] > data['end']:
            self.add_error('end', 'End date must be on or after the start date.')
        return data
