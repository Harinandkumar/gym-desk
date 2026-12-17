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
