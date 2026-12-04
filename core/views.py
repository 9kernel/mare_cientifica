"""Views responsáveis pela página pública do site."""

from django.contrib import messages
from django.shortcuts import redirect, render

from blog.models import Post

from .captcha import create_captcha, validate_captcha
from .forms import ContactForm


def home(request):
    """Exibe a landing page com as últimas postagens do Observatório."""
    ultimas_postagens = Post.objects.filter(status=Post.Status.PUBLISHED)[:3]
    return render(
        request,
        "core/home.html",
        {"ultimas_postagens": ultimas_postagens},
    )


def contato(request):
    """Exibe a página dedicada de contato e processa o formulário.

    Em requisições GET, um formulário vazio é exibido. Em requisições POST,
    os dados são validados e, se estiverem corretos, a mensagem é persistida
    no banco de dados e o visitante recebe uma confirmação.
    """
    if request.method == "POST":
        form = ContactForm(request.POST)
        form_is_valid = form.is_valid()
        captcha_is_valid = validate_captcha(
            request.session, form.cleaned_data.get("captcha", "")
        )

        if form_is_valid and captcha_is_valid:
            form.save()
            messages.success(
                request,
                "Mensagem enviada com sucesso. Entraremos em contato em breve!",
            )
            return redirect("core:contato")
        elif not captcha_is_valid and "captcha" not in form.errors:
            form.add_error(
                "captcha",
                "Os números estão incorretos ou expiraram. Tente o novo código.",
            )
    else:
        form = ContactForm()

    captcha_images = create_captcha(request.session)
    return render(
        request,
        "core/contato.html",
        {"form": form, "captcha_images": captcha_images},
    )
