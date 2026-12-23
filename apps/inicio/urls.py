from django.urls import path

from . import views


urlpatterns = [
    path("", views.pagina_principal, name="pagina_principal"),
    path("historia/", views.pagina_historia, name="pagina_historia"),
    path("galeria/", views.pagina_galeria, name="pagina_galeria"),
    path("noticias/", views.pagina_noticias, name="pagina_noticias"),
    path("presidentes/", views.pagina_presidentes, name="pagina_presidentes"),
    path("personajes/", views.pagina_personajes, name="pagina_personajes"),
    path("conjuntos/", views.pagina_conjuntos, name="pagina_conjuntos"),
    path("bloques/", views.pagina_bloques, name="pagina_bloques"),
    path("cancionero/", views.pagina_cancionero, name="pagina_cancionero"),
    path("cancionero/<int:id>/", views.pagina_detalle_cancion, name="pagina_detalle_cancion"),
    path("descargas/", views.pagina_descargas, name="pagina_descargas"),
    path("comunicados/", views.pagina_comunicados, name="pagina_comunicados"),
    path("directorio/", views.pagina_directorio, name="pagina_directorio"),
    path("contacto/", views.pagina_contacto, name="pagina_contacto"),
    path("inicio/", views.listar_presentaciones, name="listar_presentaciones"),
    path("inicio/crear/", views.crear_presentacion, name="crear_presentacion"),
    path("inicio/<int:id>/detalle/", views.detalle_presentacion, name="detalle_presentacion"),
    path("inicio/<int:id>/editar/", views.editar_presentacion, name="editar_presentacion"),
    path("inicio/<int:id>/eliminar/", views.eliminar_presentacion, name="eliminar_presentacion"),
    path("inicio/subir-imagen/", views.subir_imagen, name="subir_imagen_presentacion"),
]
