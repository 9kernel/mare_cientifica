"""Formulários utilizados no site institucional."""

from django import forms

from .models import ContactMessage


class ContactForm(forms.ModelForm):
    """Valida e salva mensagens enviadas pela seção de contato."""

    captcha = forms.CharField(
        label="Código de verificação",
        min_length=3,
        max_length=3,
        error_messages={
            "required": "Digite os três números exibidos.",
            "min_length": "O código deve ter três números.",
            "max_length": "O código deve ter três números.",
        },
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "inputmode": "numeric",
                "pattern": "[0-9]{3}",
                "placeholder": "Digite os 3 números",
            }
        ),
    )

    class Meta:
        """Configura os campos e widgets exibidos no formulário."""

        model = ContactMessage
        fields = ("name", "email", "phone", "organization", "message")
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "Seu nome",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "placeholder": "seuemail@exemplo.com",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "placeholder": "(21) 99999-9999",
                    "autocomplete": "tel",
                }
            ),
            "organization": forms.TextInput(
                attrs={
                    "placeholder": "Escola, empresa ou projeto",
                    "autocomplete": "organization",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "placeholder": "Conte um pouco sobre o que você procura...",
                    "rows": 5,
                }
            ),
        }

    def clean_captcha(self):
        """Aceita somente uma sequência de três dígitos."""
        value = self.cleaned_data["captcha"].strip()
        if not value.isascii() or not value.isdigit():
            raise forms.ValidationError("Digite somente os três números exibidos.")
        return value
