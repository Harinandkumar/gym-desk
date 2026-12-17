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
