"""Configuração do Django Admin para mensagens de contato."""

from django.contrib import admin

from .models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    """Organiza a listagem e os filtros das mensagens recebidas."""

    list_display = (
        "name",
        "email",
        "organization",
        "created_at",
        "is_read",
    )
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "phone", "organization", "message")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
