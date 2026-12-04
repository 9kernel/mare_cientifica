"""Configuração da aplicação de postagens (blog)."""

from django.apps import AppConfig


class BlogConfig(AppConfig):
    """Configura a aplicação responsável pelas postagens do Observatório."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "blog"
