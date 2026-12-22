from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse


class ContactRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_get_page_is_not_rate_limited(self):
        url = reverse('contact')
        for _ in range(8):
            response = self.client.get(url, REMOTE_ADDR='10.0.0.1')
            self.assertEqual(response.status_code, 200)

    def test_post_is_rate_limited(self):
        url = reverse('contact')
        payload = {
            'name': 'Test User',
            'email': 'visitor@example.com',
            'phone': '09120000000',
            'subject': 'Hello',
            'message': 'Test message body',
        }
        statuses = [
            self.client.post(url, payload, REMOTE_ADDR='10.0.0.2').status_code
            for _ in range(6)
        ]
        self.assertIn(403, statuses)
        self.assertEqual(statuses[:5].count(302), 5)
