"""Rotas da aplicação de postagens (blog)."""

from django.urls import path

from . import views

app_name = "blog"

urlpatterns = [
    path("", views.post_list, name="list"),
    path("post/<slug:slug>/", views.post_detail, name="detail"),
    path("gerenciar/", views.manage_list, name="manage"),
    path("gerenciar/novo/", views.post_create, name="create"),
    path("gerenciar/upload-imagem/", views.upload_image, name="upload_image"),
    path("gerenciar/<int:pk>/editar/", views.post_update, name="update"),
    path("gerenciar/<int:pk>/excluir/", views.post_delete, name="delete"),
]
