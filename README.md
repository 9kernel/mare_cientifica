# Site Django ecológico / educacional

Projeto Django básico de landing page institucional inspirado em padrões visuais de sites de educação ambiental e ciência.

## Requisitos

- Python 3.11 ou superior
- pip

## Execução no Windows PowerShell

```powershell
cd site_django_ecologico
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abra:

- Site: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Onde alterar conteúdo

- Textos e seções: `core/templates/core/home.html`
- Serviços e benefícios: `core/views.py`
- Visual: `core/static/core/css/style.css`
- Comportamentos: `core/static/core/js/main.js`
- Telefone, e-mail e redes: `core/templates/core/base.html` e `core/templates/core/home.html`

## Formulário

As mensagens enviadas são salvas em `ContactMessage` e podem ser consultadas no Django Admin.

## Imagens

O CSS utiliza imagens públicas remotas do Unsplash apenas como placeholders de desenvolvimento. Para produção, baixe imagens próprias/licenciadas e coloque-as em `core/static/core/img/`, substituindo as URLs do CSS por `{% static %}` em elementos HTML ou por caminhos relativos no próprio CSS.
