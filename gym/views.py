import csv
import uuid
from datetime import timedelta
from functools import wraps

from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, redirect_to_login
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from django.contrib import messages
from django.http import Http404, HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms import MemberForm, MembershipForm, PaymentForm, ReportForm, VoidPaymentForm
from .models import Member, Membership, Payment, Notification
from .dashboard import dashboard_data
from .reports import REPORTS, csv_value, report_data
from .services import add_membership, post_payment, void_payment


class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise self.get_invalid_login_error()


class StaffLogin(LoginView):
    authentication_form = StaffAuthenticationForm


def staff_only(view):
    @never_cache
    @wraps(view)
    def secured(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_active or not request.user.is_staff:
            raise PermissionDenied
        request.gym_demo = request.session.get('gym_demo', False) is True
        return view(request, *args, **kwargs)
    return secured


@staff_only
def dashboard(request):
    return render(request, 'gym/dashboard.html', dashboard_data(request.user, demo=request.gym_demo))




@staff_only
def members(request):
    query = request.GET.get('q', '').strip()[:100]
    today = timezone.localdate()
    periods = Membership.objects.filter(member_id=OuterRef('pk'))
    rows = Member.objects.filter(is_demo=request.gym_demo).annotate(
        active_now=Exists(periods.filter(start_on__lte=today, end_on__gte=today)),
        ever_expired=Exists(periods.filter(end_on__lt=today)),
        scheduled=Exists(periods.filter(start_on__gt=today)),
    )
    pending = Membership.ledger.with_balances().filter(member_id=OuterRef('pk'), balance_total__gt=0)
    rows = rows.annotate(pending_fees=Exists(pending))
    status = request.GET.get('status', '')
    if status == 'active':
        rows = rows.filter(active_now=True)
    elif status == 'expired':
        rows = rows.filter(active_now=False, ever_expired=True)
    elif status == 'pending':
        rows = rows.filter(pending_fees=True)
    if query:
        phone_query = ''.join(char for char in query if char in '0123456789+')
        matches = Q(name__icontains=query) | Q(code__icontains=query)
        if phone_query and all(char in '0123456789+ .()-' for char in query):
            matches |= Q(phone__icontains=phone_query)
        rows = rows.filter(matches)
    page = Paginator(rows, 24).get_page(request.GET.get('page'))
    return render(request, 'gym/members.html', {'page': page, 'query': query, 'status': status})


@staff_only
def member_detail(request, pk):
    periods = Prefetch('memberships', queryset=Membership.ledger.with_balances().select_related('plan').prefetch_related('payments'))
    member = get_object_or_404(Member.objects.prefetch_related(periods), pk=pk, is_demo=request.gym_demo)
    return render(request, 'gym/member.html', {'member': member})


@staff_only
@require_http_methods(['GET', 'POST'])
def member_edit(request, pk=None):
    member = get_object_or_404(Member, pk=pk, is_demo=request.gym_demo) if pk is not None else None
    form = MemberForm(request.POST if request.method == 'POST' else None, instance=member or Member(is_demo=request.gym_demo))
    if request.method == 'POST' and form.is_valid():
        posted_dataset = request.POST.get('workspace')
        if posted_dataset is not None and posted_dataset != ('demo' if request.gym_demo else 'live'):
            form.add_error(None, 'The workspace changed in another tab. Reopen this form before saving.')
            return render(request, 'gym/form.html', {'form': form, 'title': 'Edit member' if member else 'Add member', 'back': reverse('members')})
        try:
            with transaction.atomic():
                saved = form.save()
        except IntegrityError:
            form.add_error(None, 'Could not save: a matching record may already exist.')
        else:
            messages.success(request, 'Member updated.' if member else 'Member added.')
            return redirect('member', pk=saved.pk)
    return render(request, 'gym/form.html', {'form': form, 'title': 'Edit member' if member else 'Add member', 'back': reverse('member', args=[pk]) if member else reverse('members')})


@staff_only
@require_http_methods(['GET', 'POST'])
def membership_add(request, pk):
    member = get_object_or_404(Member, pk=pk, is_demo=request.gym_demo)
    last = member.memberships.order_by('-end_on').first()
    today = timezone.localdate()
    try:
        start = max(today, last.end_on + timedelta(days=1)) if last else today
    except OverflowError:
        start = today
    form = MembershipForm(request.POST if request.method == 'POST' else None, initial={'start_on': start, 'fee_due_on': start, 'plan': last.plan_id if last else None})
    if request.method == 'POST' and form.is_valid():
        try:
            add_membership(member, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, 'Membership saved.')
            return redirect('member', pk=pk)
    return render(request, 'gym/form.html', {'form': form, 'title': 'Renew membership' if last else 'Add membership', 'help_text': f'Member: {member.name}. Enter the agreed fee and due date for this term.', 'back': reverse('member', args=[pk])})


@staff_only
@require_http_methods(['GET', 'POST'])
def payment_add(request, pk):
    period = get_object_or_404(Membership.ledger.with_balances().select_related('member', 'plan'), pk=pk, member__is_demo=request.gym_demo)
    form = PaymentForm(request.POST if request.method == 'POST' else None, initial={'paid_on': timezone.localdate(), 'request_key': uuid.uuid4()})
    if request.method == 'POST' and form.is_valid():
        try:
            payment, created = post_payment(period, actor=request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error(None, 'Payment conflicted with another entry. Check the member history before trying again.')
        else:
            messages.success(request, 'Payment recorded.' if created else 'This payment was already recorded.')
            return redirect('receipt', token=payment.receipt)
    return render(request, 'gym/form.html', {'form': form, 'title': 'Record payment', 'help_text': f'{period.member.name} · {period.plan} · current balance ₹{period.balance_total:.2f}. This records a payment already received; it does not charge anyone.', 'back': reverse('member', args=[period.member_id])})


@staff_only
def payment_receipt(request, token):
    payment = get_object_or_404(Payment.objects.select_related('membership__member', 'membership__plan'), receipt=token, membership__member__is_demo=request.gym_demo)
    return render(request, 'gym/receipt.html', {'payment': payment})


@staff_only
@require_http_methods(['GET', 'POST'])
def payment_void(request, token):
    payment = get_object_or_404(Payment, receipt=token, membership__member__is_demo=request.gym_demo)
    if payment.voided_at:
        return redirect('receipt', token=token)
    form = VoidPaymentForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        changed = void_payment(payment, actor=request.user, **form.cleaned_data)
        if changed:
            messages.success(request, 'Payment voided. The original entry remains in history.')
        return redirect('receipt', token=token)
    return render(request, 'gym/form.html', {'form': form, 'title': 'Confirm void', 'help_text': f'Void {payment.receipt_number} (₹{payment.amount})? This changes reports and the outstanding balance, not any actual transfer.', 'submit_label': 'Void payment', 'back': reverse('receipt', args=[token])})


@staff_only
@require_POST
def dismiss_notification(request):
    if request.gym_demo:
        return redirect('dashboard')
    Notification.objects.get_or_create(owner=request.user, day=timezone.localdate())
    messages.success(request, 'Summary dismissed for today. The reminder lists remain available.')
    return redirect('dashboard')


@staff_only
def reports(request, kind='daily'):
    if kind not in REPORTS:
        raise Http404
    today = timezone.localdate()
    defaults = {'day': today, 'start': today if kind == 'expiry' else today.replace(day=1), 'end': today + timedelta(days=7) if kind == 'expiry' else today}
    filters = {key: request.GET.get(key, value) for key, value in defaults.items()}
    form = ReportForm(filters, kind=kind)
    headers, rows, total, currency = [], [], None, False
    if form.is_valid():
        data = form.cleaned_data
        headers, rows, total, currency = report_data(kind, data.get('day'), data.get('start'), data.get('end'), demo=request.gym_demo)
        if request.GET.get('export') == 'csv':
            response = HttpResponse(content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="gym-{"demo-" if request.gym_demo else ""}{kind}.csv"'
            response.write('\ufeff')
            writer = csv.writer(response)
            writer.writerow(headers)
            for row in rows:
                writer.writerow(csv_value(value) for value in row)
            return response
    table_rows = [list(zip(headers, row)) for row in rows]
    return render(request, 'gym/reports.html', {'kind': kind, 'name': REPORTS[kind], 'reports': REPORTS, 'form': form, 'headers': headers, 'rows': table_rows, 'total': total, 'currency': currency})


def manifest(request):
    return JsonResponse({
        'id': '/', 'name': 'Gym Desk', 'short_name': 'Gym Desk', 'start_url': '/', 'scope': '/', 'display': 'standalone', 'background_color': '#eef0e9', 'theme_color': '#151b15',
        'icons': [{'src': static(f'gym/icon-{size}.png'), 'sizes': f'{size}x{size}', 'type': 'image/png', 'purpose': 'any maskable'} for size in (192, 512)],
    }, content_type='application/manifest+json')


@never_cache
def service_worker(request):
    return render(request, 'gym/worker.js', content_type='text/javascript')


@staff_only
@require_POST
def switch_workspace(request):
    mode = request.POST.get('kind')
    if mode not in ('live', 'demo'):
        raise Http404
    request.session['gym_demo'] = mode == 'demo'
    return redirect('dashboard')
