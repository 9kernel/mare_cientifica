"""Modelos de dados da aplicação principal."""

from django.db import models


class ContactMessage(models.Model):
    """Armazena uma mensagem enviada pelo formulário de contato do site."""

    name = models.CharField("nome", max_length=120)
    email = models.EmailField("e-mail")
    phone = models.CharField("telefone", max_length=30, blank=True)
    organization = models.CharField("instituição", max_length=150, blank=True)
    message = models.TextField("mensagem")
    created_at = models.DateTimeField("enviada em", auto_now_add=True)
    is_read = models.BooleanField("lida", default=False)

    class Meta:
        """Metadados administrativos do modelo."""

        verbose_name = "mensagem de contato"
        verbose_name_plural = "mensagens de contato"
        ordering = ("-created_at",)

    def __str__(self):
        """Retorna uma descrição curta da mensagem no Django Admin."""
        return f"{self.name} - {self.email}"
