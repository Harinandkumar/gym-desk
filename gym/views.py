from functools import wraps

from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.cache import never_cache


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
        return view(request, *args, **kwargs)
    return secured


@staff_only
def dashboard(request):
    return render(request, 'gym/dashboard.html')


from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_http_methods

from .forms import MemberForm
from .models import Member


@staff_only
def members(request):
    query = request.GET.get('q', '').strip()[:100]
    rows = Member.objects.all()
    if query:
        rows = rows.filter(Q(name__icontains=query) | Q(code__icontains=query) | Q(phone__icontains=query))
    page = Paginator(rows, 24).get_page(request.GET.get('page'))
    return render(request, 'gym/members.html', {'page': page, 'query': query})


@staff_only
def member_detail(request, pk):
    return render(request, 'gym/member.html', {'member': get_object_or_404(Member, pk=pk)})


@staff_only
@require_http_methods(['GET', 'POST'])
def member_edit(request, pk=None):
    member = get_object_or_404(Member, pk=pk) if pk is not None else None
    form = MemberForm(request.POST if request.method == 'POST' else None, instance=member)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                saved = form.save()
        except IntegrityError:
            form.add_error(None, 'Could not save: a matching record may already exist.')
        else:
            messages.success(request, 'Member updated.' if member else 'Member added.')
            return redirect('member', pk=saved.pk)
    return render(request, 'gym/form.html', {'form': form, 'title': 'Edit member' if member else 'Add member', 'back': None})
