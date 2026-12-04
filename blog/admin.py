"""Configuração do Django Admin para postagens do blog."""

from django.contrib import admin

from .models import Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """Organiza a listagem e a edição das postagens no Django Admin."""

    list_display = ("title", "status", "author", "published_at", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "summary", "content")
    prepopulated_fields = {"slug": ("title",)}
    ordering = ("-created_at",)
