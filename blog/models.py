"""Modelos de dados da aplicação de postagens (blog)."""

from django.conf import settings
from django.db import models
from django.utils.html import strip_tags
from django.utils.text import Truncator, slugify


class Topic(models.Model):
    """Tema disponível para classificar as postagens."""

    code = models.SlugField("identificador", primary_key=True, max_length=50)
    name = models.CharField("nome", max_length=80)

    class Meta:
        ordering = ("name",)
        verbose_name = "tema"
        verbose_name_plural = "temas"

    def __str__(self):
        return self.name


class Post(models.Model):
    """Armazena uma postagem do Observatório, em rascunho ou publicada."""

    class Status(models.TextChoices):
        """Estados possíveis de publicação de uma postagem."""

        DRAFT = "draft", "Rascunho"
        PUBLISHED = "published", "Publicado"

    title = models.CharField("título", max_length=160)
    topics = models.ManyToManyField(Topic, verbose_name="temas", blank=True)
    slug = models.SlugField("slug", max_length=190, unique=True, editable=False)
    cover = models.ImageField(
        "imagem de capa",
        upload_to="blog/covers/%Y/%m/",
        blank=True,
        help_text="Exibida no card da listagem e no topo da postagem.",
    )
    summary = models.CharField(
        "resumo",
        max_length=280,
        blank=True,
        help_text="Texto curto exibido no card da listagem.",
    )
    content = models.TextField("conteúdo")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        verbose_name="autor",
        null=True,
        blank=True,
    )
    status = models.CharField(
        "situação",
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    published_at = models.DateTimeField("publicado em", null=True, blank=True)
    created_at = models.DateTimeField("criada em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizada em", auto_now=True)

    class Meta:
        """Metadados administrativos do modelo."""

        verbose_name = "postagem"
        verbose_name_plural = "postagens"
        ordering = ("-published_at", "-created_at")

    def __str__(self):
        """Retorna o título da postagem no Django Admin."""
        return self.title

    @property
    def is_published(self):
        """Indica se a postagem está publicada."""
        return self.status == self.Status.PUBLISHED

    @property
    def display_summary(self):
        """Retorna o resumo do card, gerando um a partir do conteúdo se vazio."""
        if self.summary:
            return self.summary
        return Truncator(strip_tags(self.content)).chars(160)

    def save(self, *args, **kwargs):
        """Garante um slug único gerado a partir do título."""
        if not self.slug:
            self.slug = self._gerar_slug()
        super().save(*args, **kwargs)

    def _gerar_slug(self):
        """Gera um slug a partir do título, com sufixo se já existir."""
        base = slugify(self.title)[:190] or "postagem"
        slug = base
        indice = 2
        while Post.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f"{base}-{indice}"
            indice += 1
        return slug
