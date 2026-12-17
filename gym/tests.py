from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class AuthTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user('owner', password='demo-long-password', is_staff=True)
        self.other = get_user_model().objects.create_user('viewer', password='demo-long-password')

    def test_dashboard_is_staff_only(self):
        self.assertRedirects(self.client.get('/'), '/login/?next=/')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get('/').status_code, 403)

    def test_staff_login_and_post_logout(self):
        response = self.client.post(reverse('login'), {'username': 'owner', 'password': 'demo-long-password'})
        self.assertRedirects(response, '/')
        self.assertIn('no-store', self.client.get('/')['Cache-Control'])
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), '/login/')
        self.assertEqual(self.client.get('/').status_code, 302)

    def test_nonstaff_login_rejected_and_csrf_enforced(self):
        response = self.client.post('/login/', {'username': 'viewer', 'password': 'demo-long-password'})
        self.assertContains(response, 'Please enter a correct')
        self.assertEqual(Client(enforce_csrf_checks=True).post('/login/', {}).status_code, 403)


from .models import Member


class MemberTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user('owner', is_staff=True))

    def test_create_edit_search_and_duplicate(self):
        values = {'name': '  Jamie   Rao ', 'phone': '99999-00001', 'age': 24, 'registered_on': '2026-05-01'}
        response = self.client.post('/members/add/', values)
        self.assertEqual(response.status_code, 302)
        member = Member.objects.get()
        self.assertEqual(member.name, 'Jamie Rao')
        self.assertEqual(member.phone, '+919999900001')
        self.assertTrue(member.code.startswith('GYM-'))
        for q in ('jamie', '9999900001', member.code):
            self.assertContains(self.client.get('/members/', {'q': q}), 'Jamie Rao')
        self.assertContains(self.client.get(response.url), member.code)
        self.assertContains(self.client.post('/members/add/', {**values, 'name': 'JAMIE RAO'}), 'already exists')
        self.assertEqual(Member.objects.count(), 1)
        self.assertEqual(self.client.post(f'/members/{member.pk}/edit/', {**values, 'age': 25}).status_code, 302)
        member.refresh_from_db()
        self.assertEqual(member.age, 25)


from datetime import date, timedelta
from django.utils import timezone
from .models import Membership, MembershipPlan
from .services import membership_end


class MembershipTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user('owner', is_staff=True))
        self.member = Member.objects.create(name='Example Member', phone='+919999900000')
        self.plan = MembershipPlan.objects.get(months=1)

    def test_plan_lengths_and_month_edges(self):
        self.assertEqual(list(MembershipPlan.objects.values_list('months', flat=True)), [1, 3, 6, 12])
        self.assertEqual(membership_end(date(2028, 1, 31), 1), date(2028, 2, 29))
        self.assertEqual(membership_end(date(2026, 1, 1), 1), date(2026, 1, 31))
        self.assertEqual(membership_end(date(2026, 1, 15), 1), date(2026, 2, 14))

    def test_renew_preserves_history_and_refuses_overlap(self):
        url = reverse('membership_add', args=[self.member.pk])
        today = timezone.localdate()
        data = {'plan': self.plan.pk, 'start_on': today - timedelta(days=70), 'fee_due_on': today, 'fee': '1250.50'}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertContains(self.client.get('/members/', {'status': 'expired'}), self.member.name)
        self.assertContains(self.client.post(url, data), 'overlap')
        self.assertEqual(self.client.post(url, {**data, 'start_on': today}).status_code, 302)
        self.assertEqual(Membership.objects.filter(member=self.member).count(), 2)
        self.assertContains(self.client.get('/members/', {'status': 'active'}), self.member.name)
        self.assertNotContains(self.client.get('/members/', {'status': 'expired'}), self.member.name)


import uuid
from decimal import Decimal
from .models import Payment


class PaymentTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user('owner', is_staff=True))
        person = Member.objects.create(name='Payment Example', phone='+919999900000')
        today = timezone.localdate()
        self.period = Membership.objects.create(member=person, plan=MembershipPlan.objects.get(months=1), fee=1000, start_on=today, end_on=today + timedelta(days=25), fee_due_on=today)
        self.url = reverse('payment_add', args=[self.period.pk])
        self.data = {'amount': '400.00', 'method': 'cash', 'paid_on': today, 'request_key': uuid.uuid4()}

    def balance(self):
        return Membership.ledger.with_balances().get(pk=self.period.pk).balance_total

    def test_partials_duplicate_overpayment_receipt_and_void(self):
        self.assertContains(self.client.get('/members/', {'status': 'pending'}), 'Payment Example')
        result = self.client.post(self.url, self.data)
        self.assertEqual(result.status_code, 302)
        self.assertContains(self.client.get(result.url), 'Payment receipt')
        self.assertEqual(self.client.post(self.url, self.data).url, result.url)
        self.assertContains(self.client.post(self.url, {**self.data, 'request_key': uuid.uuid4()}), 'identical cash payment')
        self.assertEqual(self.balance(), Decimal('600.00'))
        self.assertContains(self.client.post(self.url, {**self.data, 'request_key': uuid.uuid4(), 'amount': '600.01'}), 'outstanding balance')
        self.assertEqual(self.client.post(self.url, {**self.data, 'request_key': uuid.uuid4(), 'amount': '600.00', 'method': 'upi', 'reference': 'demo-187'}).status_code, 302)
        self.assertEqual(self.balance(), 0)
        self.assertNotContains(self.client.get('/members/', {'status': 'pending'}), 'Payment Example')
        first = Payment.objects.get(amount=400)
        response = self.client.post(reverse('payment_void', args=[first.receipt]), {'reason': 'Duplicate in manual register'})
        self.assertContains(self.client.get(response.url), 'VOID')
        self.assertEqual(self.balance(), 400)
        self.assertEqual(Payment.objects.count(), 2)

    def test_electronic_reference_required(self):
        self.assertContains(self.client.post(self.url, {**self.data, 'method': 'bank'}), 'Enter the transfer reference')
        self.assertFalse(Payment.objects.exists())


from .models import Notification


class DashboardTests(TestCase):
    def test_dynamic_reminders_revenue_and_owner_only_dismissal(self):
        owner = get_user_model().objects.create_user('owner', is_staff=True)
        self.client.force_login(owner)
        today = timezone.localdate()
        plan = MembershipPlan.objects.get(months=1)
        member = Member.objects.create(name='Reminder Example', phone='+919999900000')
        membership = Membership.objects.create(member=member, plan=plan, fee=1000, start_on=today-timedelta(days=25), end_on=today+timedelta(days=4), fee_due_on=today-timedelta(days=2))
        Payment.objects.create(membership=membership, amount=100, paid_on=today, method='cash', request_key=uuid.uuid4(), posted_by=owner)
        result = self.client.get('/')
        self.assertContains(result, '2 days late')
        self.assertEqual(result.context['metrics'][4][1], 100)
        self.assertEqual(result.context['overdue'][0].balance_total, 900)
        self.assertEqual(result.context['expiring'][0].pk, membership.pk)
        self.assertEqual(self.client.get('/reminders/dismiss/').status_code, 405)
        self.client.post('/reminders/dismiss/')
        self.assertTrue(Notification.objects.filter(owner=owner, day=today).exists())
        self.assertTrue(self.client.get('/').context['alert_dismissed'])
        self.client.force_login(get_user_model().objects.create_user('second', is_staff=True))
        self.assertFalse(self.client.get('/').context['alert_dismissed'])


class ReportsTests(TestCase):
    def test_every_report_csv_and_no_unauthenticated_export(self):
        self.assertEqual(self.client.get('/reports/daily/?export=csv').status_code, 302)
        self.client.force_login(get_user_model().objects.create_user('owner', is_staff=True))
        Member.objects.create(name='=Example', phone='+919999900000')
        for kind in ('daily', 'monthly', 'yearly', 'pending', 'registrations', 'expiry'):
            self.assertEqual(self.client.get(f'/reports/{kind}/').status_code, 200)
            response = self.client.get(f'/reports/{kind}/?export=csv')
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response['Content-Type'].startswith('text/csv'))
            self.assertIn('no-store', response['Cache-Control'])
        csv_data = self.client.get('/reports/registrations/?export=csv').content.decode('utf-8-sig')
        self.assertIn("'=Example", csv_data)
        self.assertIn("'+919999900000", csv_data)
        self.assertContains(self.client.get('/reports/registrations/?start=2026-02-01&end=2026-01-01'), 'on or after')


class PwaTests(TestCase):
    def test_public_shell_does_not_embed_data_or_cache(self):
        from django.contrib.staticfiles import finders
        metadata = self.client.get('/manifest.webmanifest').json()
        self.assertEqual(metadata['name'], 'Gym Desk')
        self.assertEqual(metadata['start_url'], '/')
        for icon in metadata['icons']:
            self.assertTrue(finders.find(icon['src'].removeprefix('/static/')))
        worker = self.client.get('/gym-worker.js')
        self.assertEqual(worker['Content-Type'], 'text/javascript')
        self.assertNotContains(worker, 'caches.open')
        self.assertIn('no-store', worker['Cache-Control'])


class MoneyPrecisionTests(TestCase):
    def test_exact_small_partial_payments_do_not_leave_a_balance(self):
        from .services import post_payment
        owner = get_user_model().objects.create_user('owner', is_staff=True)
        member = Member.objects.create(name='Precision Test', phone='+919999900000')
        today = timezone.localdate()
        membership = Membership.objects.create(member=member, plan=MembershipPlan.objects.get(months=1), fee=Decimal('0.30'), start_on=today, end_on=today, fee_due_on=today)
        for amount in [Decimal('0.10'), Decimal('0.20')]:
            post_payment(membership, actor=owner, amount=amount, paid_on=today, method='cash', reference='', request_key=uuid.uuid4())
        self.assertFalse(Membership.ledger.with_balances().filter(balance_total__gt=0).exists())


class WorkspaceTests(TestCase):
    def test_isolated_demo_data_dashboard_rules_and_removal(self):
        from django.core.management import call_command
        from io import StringIO
        owner = get_user_model().objects.create_user('owner', is_staff=True)
        self.client.force_login(owner)
        existing = Member.objects.create(name='Live Example', phone='+919999900000')
        call_command('seed_gym_demo', owner='owner', stdout=StringIO())
        call_command('seed_gym_demo', owner='owner', stdout=StringIO())
        self.assertEqual(Member.objects.filter(is_demo=True).count(), 36)
        demo = Member.objects.filter(is_demo=True).first()
        self.assertContains(self.client.get('/members/'), 'Live Example')
        self.assertNotContains(self.client.get('/members/'), demo.name)
        self.assertEqual(self.client.get(reverse('member', args=[demo.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('switch_workspace')).status_code, 405)
        self.client.post(reverse('switch_workspace'), {'kind': 'demo'})
        data = self.client.get('/').context
        self.assertEqual(data['metrics'][0][1], 36)
        for key in ('due_today', 'overdue', 'upcoming', 'later', 'expiring', 'expired'):
            self.assertTrue(data[key], key)
        self.assertTrue(all(row.fee_due_on > data['today'] + timedelta(days=7) for row in data['later']))
        self.assertEqual(data['upcoming_count'], len(data['upcoming'])+len(data['later']))
        self.assertEqual(self.client.get(reverse('member', args=[existing.pk])).status_code, 404)
        self.assertNotContains(self.client.get('/members/'), 'Live Example')
        demo_csv = self.client.get('/reports/daily/?export=csv')
        self.assertIn('gym-demo-daily.csv', demo_csv['Content-Disposition'])
        self.assertIn('DEMO-', demo_csv.content.decode('utf-8-sig'))
        self.assertContains(self.client.post('/members/add/', {'name':'Cross-tab test','phone':'9999900007','registered_on':data['today'],'workspace':'live'}), 'workspace changed')
        self.assertFalse(Member.objects.filter(name='Cross-tab test').exists())
        call_command('purge_gym_demo', confirm=True, stdout=StringIO())
        self.assertEqual(list(Member.objects.all()), [existing])
        self.assertFalse(Payment.objects.exists())
