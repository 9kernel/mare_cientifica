"""Configuração da aplicação Core."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Configura a aplicação responsável pelo site institucional."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
