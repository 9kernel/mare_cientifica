"""Testes das postagens do blog, do upload de imagens e da sanitização."""

import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image as PILImage

from .forms import PostForm
from .models import Post, Topic

MEDIA_ROOT_TEMPORARIO = tempfile.mkdtemp()


def criar_imagem(nome="teste.png", formato="PNG", tamanho=(10, 10)):
    """Gera uma imagem válida em memória para uso nos testes."""
    buffer = BytesIO()
    PILImage.new("RGB", tamanho, (98, 51, 102)).save(buffer, formato)
    buffer.seek(0)
    return SimpleUploadedFile(nome, buffer.read(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA_ROOT_TEMPORARIO)
class BlogTests(TestCase):
    """Cobre o ciclo de publicação, a área da equipe e o upload de imagens."""

    @classmethod
    def setUpTestData(cls):
        """Cria um usuário da equipe e um visitante comum para os testes."""
        cls.equipe = get_user_model().objects.create_user(
            "equipe", "equipe@example.com", "senha-forte-123", is_staff=True
        )
        get_user_model().objects.create_user("visitante", "visit@example.com", "senha-forte-123")

    def entrar_como_equipe(self):
        """Autentica o cliente de testes como membro da equipe."""
        self.client.force_login(self.equipe)

    def test_admin_adiciona_postagem_com_slug_automatico(self):
        admin = get_user_model().objects.create_superuser("admin-blog")
        self.client.force_login(admin)
        url = reverse("admin:blog_post_add")

        self.assertEqual(self.client.get(url, secure=True).status_code, 200)
        response = self.client.post(
            url,
            {"title": "Maré no Django Admin", "content": "Conteúdo.", "status": Post.Status.DRAFT},
            secure=True,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Post.objects.get().slug, "mare-no-django-admin")

    def test_gerenciar_exige_login_de_equipe(self):
        """Rotas de gerenciamento redirecionam visitantes para o login."""
        for url in (
            reverse("blog:manage"),
            reverse("blog:create"),
            reverse("blog:update", args=[1]),
            reverse("blog:delete", args=[1]),
        ):
            response = self.client.get(url, secure=True)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("core:login"), response.url)

    def test_editor_classifica_postagem_e_lista_filtra_por_tema(self):
        self.entrar_como_equipe()
        temas = ["educacao-ambiental", "agua-e-rios"]
        self.assertEqual(Topic.objects.count(), 8)
        dados = {
            "title": "Oficina na nascente",
            "content": "<p>Atividade em campo.</p>",
            "status": Post.Status.PUBLISHED,
            "topics": temas,
        }
        resposta = self.client.post(reverse("blog:create"), dados, secure=True)
        self.assertEqual(resposta.status_code, 302)
        postagem = Post.objects.get()
        self.assertCountEqual(postagem.topics.values_list("pk", flat=True), temas)
        Post.objects.create(title="Postagem antiga", content="Texto", status=Post.Status.PUBLISHED)

        lista = reverse("blog:list")
        filtrada = self.client.get(lista, {"tema": temas[0]}, secure=True)
        self.assertContains(filtrada, postagem.title)
        self.assertNotContains(filtrada, "Postagem antiga")
        self.assertContains(self.client.get(lista, secure=True), "Postagem antiga")
        detalhe = self.client.get(reverse("blog:detail", args=[postagem.slug]), secure=True)
        self.assertContains(detalhe, f'{lista}?tema={temas[1]}')

        dados["topics"] = [temas[1]]
        resposta = self.client.post(reverse("blog:update", args=[postagem.pk]), dados, secure=True)
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(list(postagem.topics.values_list("pk", flat=True)), [temas[1]])

    def test_upload_exige_login_de_equipe(self):
        """O endpoint de upload rejeita requisições anônimas."""
        response = self.client.post(
            reverse("blog:upload_image"), {"file-0": criar_imagem()}, secure=True
        )
        self.assertEqual(response.status_code, 302)

    def test_rascunho_nao_aparece_publicamente(self):
        """Postagem em rascunho fica invisível na lista e no detalhe público."""
        self.entrar_como_equipe()
        response = self.client.post(
            reverse("blog:create"),
            {"title": "Primeira maré", "content": "<p>Conteúdo inicial.</p>", "status": "draft"},
            secure=True,
        )
        self.assertEqual(response.status_code, 302)
        postagem = Post.objects.get()

        self.client.logout()
        lista = self.client.get(reverse("blog:list"), secure=True)
        self.assertNotContains(lista, "Primeira maré")
        detalhe = self.client.get(
            reverse("blog:detail", args=[postagem.slug]), secure=True
        )
        self.assertEqual(detalhe.status_code, 404)

    def test_publicacao_aparece_na_lista_e_no_detalhe(self):
        """Ao publicar, a postagem aparece na lista e o detalhe fica público."""
        self.entrar_como_equipe()
        self.client.post(
            reverse("blog:create"),
            {"title": "Ciência em movimento", "content": "<p>Texto publicado.</p>", "status": "published"},
            secure=True,
        )
        postagem = Post.objects.get()
        self.assertIsNotNone(postagem.published_at)

        lista = self.client.get(reverse("blog:list"), secure=True)
        self.assertContains(lista, "Ciência em movimento")
        detalhe = self.client.get(
            reverse("blog:detail", args=[postagem.slug]), secure=True
        )
        self.assertContains(detalhe, "Texto publicado.")

    def test_rascunho_visivel_para_equipe_com_aviso(self):
        """A equipe pré-visualiza rascunhos e vê o aviso de pré-visualização."""
        self.entrar_como_equipe()
        self.client.post(
            reverse("blog:create"),
            {"title": "Rascunho interno", "content": "<p>Em construção.</p>", "status": "draft"},
            secure=True,
        )
        postagem = Post.objects.get()
        detalhe = self.client.get(
            reverse("blog:detail", args=[postagem.slug]), secure=True
        )
        self.assertContains(detalhe, "Pré-visualização de rascunho")

    def test_conteudo_eh_sanitizeado(self):
        """Scripts e eventos são removidos do conteúdo antes de salvar."""
        conteudo = (
            "<p>Texto ok</p><script>alert(1)</script>"
            '<img src="/media/x.png" onerror="alert(2)">'
            '<a href="javascript:mal()" target="_blank">link</a>'
        )
        form = PostForm(data={"title": "Segurança", "content": conteudo, "status": "draft"})
        self.assertTrue(form.is_valid(), form.errors)
        limpo = form.cleaned_data["content"]

        self.assertNotIn("<script", limpo)
        self.assertNotIn("onerror", limpo)
        self.assertNotIn("javascript:", limpo)
        self.assertIn("<p>Texto ok</p>", limpo)
        self.assertIn("<img", limpo)

    def test_slugs_duplicados_ganham_sufixo(self):
        """Postagens com títulos iguais recebem slugs distintos."""
        self.entrar_como_equipe()
        dados = {"title": "Mesma Maré", "content": "<p>x</p>", "status": "published"}
        self.client.post(reverse("blog:create"), dados, secure=True)
        self.client.post(reverse("blog:create"), dados, secure=True)
        slugs = list(Post.objects.values_list("slug", flat=True))
        self.assertEqual(len(slugs), 2)
        self.assertNotEqual(*slugs)

    def test_upload_valido_por_equipe(self):
        """A equipe envia uma imagem e recebe a URL otimizada no formato do SunEditor."""
        self.entrar_como_equipe()
        imagem_grande = criar_imagem(nome="grande.png", tamanho=(2400, 1600))
        response = self.client.post(
            reverse("blog:upload_image"), {"file-0": imagem_grande}, secure=True
        )
        self.assertEqual(response.status_code, 200)
        dados = response.json()
        self.assertEqual(dados["errorMessage"], "")
        url = dados["result"][0]["url"]
        self.assertTrue(url.startswith("/"))
        self.assertTrue(dados["result"][0]["size"] > 0)

        # A imagem é re-encodada em JPEG com largura máxima de 1200 px.
        self.assertTrue(url.endswith(".jpg"))
        arquivos = list(Path(MEDIA_ROOT_TEMPORARIO).rglob("*.jpg"))
        self.assertTrue(arquivos)
        with PILImage.open(arquivos[0]) as salva:
            self.assertEqual(salva.format, "JPEG")
            self.assertLessEqual(salva.width, 1200)
            self.assertEqual(salva.width, 1200)

    def test_upload_com_transparencia_vira_webp(self):
        """Imagens com canal alfa são convertidas para WebP preservando a transparência."""
        self.entrar_como_equipe()
        buffer = BytesIO()
        PILImage.new("RGBA", (200, 100), (98, 51, 102, 0)).save(buffer, "PNG")
        buffer.seek(0)
        arquivo = SimpleUploadedFile("transparente.png", buffer.read(), content_type="image/png")

        response = self.client.post(
            reverse("blog:upload_image"), {"file-0": arquivo}, secure=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["result"][0]["url"].endswith(".webp"))

    def test_upload_rejeita_arquivo_invalido(self):
        """O upload rejeita arquivos que não são imagens."""
        self.entrar_como_equipe()
        arquivo = SimpleUploadedFile("nao-imagem.png", b"conteudo falso", content_type="image/png")
        response = self.client.post(
            reverse("blog:upload_image"), {"file-0": arquivo}, secure=True
        )
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json()["errorMessage"])

    def test_home_exibe_ultimas_postagens(self):
        """A landing page mostra as últimas postagens publicadas."""
        Post.objects.create(
            title="Postagem da home",
            content="<p>home</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        resposta = self.client.get(reverse("core:home"), secure=True)
        self.assertContains(resposta, "Postagem da home")
