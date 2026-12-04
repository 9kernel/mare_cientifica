"""Views da aplicação de postagens (blog)."""

from pathlib import Path

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from PIL import Image, ImageOps, UnidentifiedImageError

from .forms import PostForm
from .models import Post, Topic

POSTS_POR_PAGINA = 6
TAMANHO_MAXIMO_IMAGEM = 5 * 1024 * 1024  # 5 MB
LARGURA_MAXIMA_IMAGEM = 1200
QUALIDADE_JPEG = 85
QUALIDADE_WEBP = 90
FORMATOS_IMAGEM_PERMITIDOS = {"JPEG", "PNG", "GIF", "WEBP"}


def post_list(request):
    """Exibe a lista pública de postagens publicadas, paginada."""
    postagens = Post.objects.filter(status=Post.Status.PUBLISHED)
    temas = list(Topic.objects.all())
    codigo = request.GET.get("tema")
    tema_atual = next((tema for tema in temas if tema.code == codigo), None)
    if tema_atual:
        postagens = postagens.filter(topics=tema_atual)
    paginator = Paginator(postagens, POSTS_POR_PAGINA)
    pagina = paginator.get_page(request.GET.get("page"))
    return render(
        request, "blog/post_list.html",
        {"pagina": pagina, "temas": temas, "tema_atual": tema_atual},
    )


def post_detail(request, slug):
    """Exibe uma postagem publicada; a equipe pode pré-visualizar rascunhos."""
    postagem = get_object_or_404(Post, slug=slug)
    eh_rascunho = not postagem.is_published
    if eh_rascunho and not request.user.is_staff:
        raise Http404("Postagem não encontrada.")
    return render(
        request,
        "blog/post_detail.html",
        {"postagem": postagem, "eh_rascunho": eh_rascunho},
    )


@staff_member_required(login_url="core:login")
def manage_list(request):
    """Exibe o painel da equipe com todas as postagens."""
    postagens = Post.objects.all()
    return render(request, "blog/manage_list.html", {"postagens": postagens})


@staff_member_required(login_url="core:login")
def post_create(request):
    """Cria uma nova postagem a partir do formulário com editor visual."""
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            postagem = form.save(commit=False)
            postagem.author = request.user
            _definir_publicado_em(postagem)
            with transaction.atomic():
                postagem.save()
                form.save_m2m()
            messages.success(request, "Postagem salva com sucesso.")
            return redirect("blog:manage")
    else:
        form = PostForm()
    return render(request, "blog/post_form.html", {"form": form})


@staff_member_required(login_url="core:login")
def post_update(request, pk):
    """Edita uma postagem existente."""
    postagem = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=postagem)
        if form.is_valid():
            postagem = form.save(commit=False)
            _definir_publicado_em(postagem)
            with transaction.atomic():
                postagem.save()
                form.save_m2m()
            messages.success(request, "Postagem atualizada com sucesso.")
            return redirect("blog:manage")
    else:
        form = PostForm(instance=postagem)
    return render(request, "blog/post_form.html", {"form": form, "postagem": postagem})


@staff_member_required(login_url="core:login")
def post_delete(request, pk):
    """Exibe a confirmação de exclusão e remove a postagem."""
    postagem = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        postagem.delete()
        messages.success(request, "Postagem excluída.")
        return redirect("blog:manage")
    return render(request, "blog/post_delete.html", {"postagem": postagem})


@staff_member_required(login_url="core:login")
@require_POST
def upload_image(request):
    """Recebe uma imagem do editor e a salva, no formato esperado pelo SunEditor."""
    # O SunEditor envia os arquivos nos campos "file-0", "file-1", ...
    arquivo = next(iter(request.FILES.values()), None)
    if not arquivo:
        return JsonResponse(
            {"errorMessage": "Nenhuma imagem enviada.", "result": []}, status=400
        )
    if arquivo.size > TAMANHO_MAXIMO_IMAGEM:
        return JsonResponse(
            {"errorMessage": "A imagem excede o limite de 5 MB.", "result": []},
            status=400,
        )

    try:
        imagem = Image.open(arquivo)
        imagem.verify()
    except (UnidentifiedImageError, OSError):
        return JsonResponse(
            {"errorMessage": "O arquivo enviado não é uma imagem válida.", "result": []},
            status=400,
        )
    if imagem.format not in FORMATOS_IMAGEM_PERMITIDOS:
        return JsonResponse(
            {"errorMessage": "Formato não suportado. Use PNG, JPG, GIF ou WEBP.", "result": []},
            status=400,
        )

    arquivo.seek(0)
    conteudo_otimizado, extensao = _otimizar_imagem(arquivo)
    nome_base = Path(arquivo.name).stem or "imagem"
    caminho = default_storage.save(
        f"blog/content/{timezone.localdate():%Y/%m}/{nome_base}{extensao}",
        conteudo_otimizado,
    )
    return JsonResponse(
        {
            "errorMessage": "",
            "result": [
                {
                    "url": default_storage.url(caminho),
                    "name": arquivo.name,
                    "size": conteudo_otimizado.size,
                }
            ],
        }
    )


def _otimizar_imagem(arquivo):
    """Corrige a rotação EXIF, limita a largura e re-encoda a imagem do editor.

    Imagens opacas viram JPEG (qualidade 85); imagens com transparência viram
    WebP (qualidade 90). A largura é limitada a LARGURA_MAXIMA_IMAGEM px,
    mantendo a proporção.
    """
    imagem = Image.open(arquivo)
    imagem = ImageOps.exif_transpose(imagem)

    tem_alpha = imagem.mode in ("RGBA", "LA") or (
        imagem.mode == "P" and "transparency" in imagem.info
    )

    if imagem.width > LARGURA_MAXIMA_IMAGEM:
        nova_altura = max(1, round(imagem.height * LARGURA_MAXIMA_IMAGEM / imagem.width))
        imagem = imagem.resize((LARGURA_MAXIMA_IMAGEM, nova_altura), Image.LANCZOS)

    buffer = ContentFile(b"")
    if tem_alpha:
        imagem.save(buffer, format="WEBP", quality=QUALIDADE_WEBP)
        return buffer, ".webp"
    imagem.convert("RGB").save(buffer, format="JPEG", quality=QUALIDADE_JPEG, optimize=True)
    return buffer, ".jpg"


def _definir_publicado_em(postagem):
    """Define a data de publicação na primeira vez que a postagem é publicada."""
    if postagem.is_published and postagem.published_at is None:
        postagem.published_at = timezone.now()
