"""Formulários da aplicação de postagens (blog)."""

import nh3
from django import forms

from .models import Post

# Tags e atributos permitidos no conteúdo gerado pelo editor visual.
# Qualquer outra marcação (scripts, eventos, estilos globais) é removida.
CONTEUDO_TAGS = {
    "p",
    "br",
    "h2",
    "h3",
    "h4",
    "blockquote",
    "ul",
    "ol",
    "li",
    "strong",
    "em",
    "u",
    "s",
    "sub",
    "sup",
    "hr",
    "a",
    "img",
    "figure",
    "figcaption",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
}

CONTEUDO_ATRIBUTOS = {
    # O nh3 gerencia o atributo "rel" dos links automaticamente (link_rel).
    "a": {"href", "target"},
    "img": {"src", "alt", "width", "height", "style"},
    "figure": {"style"},
}

CONTEUDO_ESQUEMAS_URL = {"http", "https", "mailto"}


class PostForm(forms.ModelForm):
    """Formulário de criação e edição de postagens do blog."""

    class Meta:
        """Configuração de campos e widgets do formulário."""

        model = Post
        fields = ("title", "summary", "cover", "status", "topics", "content")
        widgets = {
            "topics": forms.CheckboxSelectMultiple,
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Título da postagem",
                    "autocomplete": "off",
                }
            ),
            "summary": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Texto curto exibido no card da listagem (opcional).",
                }
            ),
            "content": forms.Textarea(
                attrs={
                    "class": "editor-source",
                    "aria-label": "Conteúdo da postagem",
                }
            ),
        }

    def clean_content(self):
        """Sanitiza o HTML vindo do editor antes de armazená-lo."""
        return nh3.clean(
            self.cleaned_data.get("content", ""),
            tags=CONTEUDO_TAGS,
            attributes=CONTEUDO_ATRIBUTOS,
            url_schemes=CONTEUDO_ESQUEMAS_URL,
        )
