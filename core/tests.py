"""Testes do formulário de contato e de seu CAPTCHA."""

import time

from django.test import TestCase
from django.urls import reverse
from django.utils.crypto import salted_hmac

from .captcha import SESSION_CREATED_KEY, SESSION_DIGEST_KEY
from .models import ContactMessage


class ContactCaptchaTests(TestCase):
    form_data = {
        "name": "Pessoa Teste",
        "email": "pessoa@example.com",
        "phone": "",
        "organization": "Projeto",
        "message": "Mensagem de teste",
        "captcha": "123",
    }

    def set_captcha(self, code="123", created_at=None):
        session = self.client.session
        session[SESSION_DIGEST_KEY] = salted_hmac(
            "mare.contact-captcha", code
        ).hexdigest()
        session[SESSION_CREATED_KEY] = created_at or int(time.time())
        session.save()

    def test_page_displays_three_digit_images(self):
        response = self.client.get(reverse("core:contato"), secure=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.count(b"data:image/png;base64,"), 3)

    def test_correct_captcha_saves_message(self):
        self.set_captcha()

        response = self.client.post(reverse("core:contato"), self.form_data, secure=True)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("core:contato"))
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_wrong_captcha_does_not_save_message(self):
        self.set_captcha("999")

        response = self.client.post(reverse("core:contato"), self.form_data, secure=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "incorretos ou expiraram")
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_expired_captcha_does_not_save_message(self):
        self.set_captcha(created_at=int(time.time()) - 601)

        response = self.client.post(reverse("core:contato"), self.form_data, secure=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
