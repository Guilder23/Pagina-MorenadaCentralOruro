import copy
import re
from html import unescape
from types import SimpleNamespace

import bleach
from django.contrib import messages
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Prefetch, Q
from django.core.files.storage import default_storage
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.safestring import mark_safe
from django.utils.html import strip_tags
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect

from apps.bloques.models import Bloque
from apps.cancionero.models import Cancion
from apps.comunicados.models import Comunicado
from apps.conjuntos.models import Conjunto
from apps.descargas.models import Descarga
from apps.directorio.models import GestionDirectorio, SeccionDirectorio
from apps.historia.models import Historia
from apps.inicio.facebook import obtener_publicaciones_facebook
from apps.inicio.models import Presentacion
from apps.personajes.models import Personaje
from apps.presidentes.models import Presidente
from apps.usuarios.decorators import role_required

SITIO_OFICIAL = "https://morenadacentral.com.bo/"

_BLOCK_ENDINGS = re.compile(r"</(?:p|div|li|h[1-6]|blockquote)\s*>", re.IGNORECASE)
_BREAKS = re.compile(r"<br\s*/?>", re.IGNORECASE)
_SPACES = re.compile(r"[ \t\f\v]+")

REDES_SOCIALES = [
    {
        "nombre": "Facebook",
        "url": "https://www.facebook.com/fraternidadmorenada.centraloruro.5",
    },
    {
        "nombre": "Instagram",
        "url": "https://www.instagram.com/frat.morenadacentraloruro/",
    },
    {
        "nombre": "TikTok",
        "url": "https://www.tiktok.com/@morenadacentraloruro",
    },
    {
        "nombre": "YouTube",
        "url": "https://www.youtube.com/@CentralTvBolivia",
    },
]

CONTACTO_OFICIAL = {
    "direccion": "Av. 6 de Agosto N° 724 entre 1° de noviembre y León, Oruro - Bolivia",
    "correo": "info@morenadacentral.com.bo",
}

FOTOS_GALERIA = [
    {
        "archivo": "media/pagina_principal/portada-morenada.jpg",
        "titulo": "Morenada central 2026",
        "titulo_original": "Morenada central 2026",
        "descripcion": "Morenada Central Oruro, fotografía del Carnaval 2026.",
        "autor": "RAFAEL BERNAL 123",
        "fuente": "https://commons.wikimedia.org/wiki/File:Morenada_central_2026.jpg",
        "sitio_fuente": "Wikimedia Commons",
        "licencia": "CC BY-SA 4.0",
        "licencia_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    {
        "archivo": "media/pagina_principal/morenada-avenida-civica.jpg",
        "titulo": "Avenida Cívica",
        "titulo_original": "Bailarina de la Fraternidad Morenada Central Oruro en la Avenida Civica",
        "descripcion": "Bailarina de la Fraternidad Morenada Central Oruro.",
        "autor": "Kiqegiro",
        "fuente": "https://commons.wikimedia.org/wiki/File:Bailarina_de_la_Fraternidad_Morenada_Central_Oruro_en_la_Avenida_Civica.jpg",
        "sitio_fuente": "Wikimedia Commons",
        "licencia": "CC BY-SA 4.0",
        "licencia_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    {
        "archivo": "media/pagina_principal/morenada-plaza.jpg",
        "titulo": "Plaza 10 de Febrero",
        "titulo_original": "Bailarina de la Fraternidad Morenada Central Oruro en la Plaza 10 de Febrero",
        "descripcion": "Bailarina de la Fraternidad Morenada Central Oruro.",
        "autor": "Kiqegiro",
        "fuente": "https://commons.wikimedia.org/wiki/File:Bailarina_de_la_Fraternidad_Morenada_Central_Oruro_en_la_Plaza_10_de_Ferbero.jpg",
        "sitio_fuente": "Wikimedia Commons",
        "licencia": "CC BY-SA 4.0",
        "licencia_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    {
        "archivo": "media/pagina_principal/morenada-carnaval-flickr-c.jpg",
        "titulo": "Morenada C",
        "titulo_original": "Morenada C",
        "descripcion": "Danzarines de la Morenada durante el Carnaval de Oruro.",
        "autor": "CassandraW1",
        "fuente": "https://www.flickr.com/photos/47036637@N06/4311552750",
        "sitio_fuente": "Flickr",
        "licencia": "CC BY 2.0",
        "licencia_url": "https://creativecommons.org/licenses/by/2.0/",
    },
    {
        "archivo": "media/pagina_principal/morenada-carnaval-flickr-d.jpg",
        "titulo": "Morenada D",
        "titulo_original": "Morenada D",
        "descripcion": "Máscara de un danzarín de la Morenada en el Carnaval de Oruro.",
        "autor": "CassandraW1",
        "fuente": "https://www.flickr.com/photos/47036637@N06/4310814849",
        "sitio_fuente": "Flickr",
        "licencia": "CC BY 2.0",
        "licencia_url": "https://creativecommons.org/licenses/by/2.0/",
    },
]

FOTO_POR_SECCION = {
    "historia": 2,
    "galeria": 1,
    "noticias": 2,
    "presidentes": 1,
    "personajes": 2,
    "conjuntos": 0,
    "bloques": 1,
    "cancionero": 2,
    "descargas": 1,
    "comunicados": 0,
    "directorio": 2,
    "contacto": 1,
}


def _texto_publico(value):
    text = str(value or "")
    text = _BLOCK_ENDINGS.sub("\n", text)
    text = _BREAKS.sub("\n", text)
    text = unescape(strip_tags(text)).replace("\xa0", " ")
    lines = [_SPACES.sub(" ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _registros_texto_limpio(registros, *campos):
    resultado = []
    for registro in registros:
        copia = copy.copy(registro)
        for campo in campos:
            setattr(copia, campo, _texto_publico(getattr(registro, campo)))
        resultado.append(copia)
    return resultado


def _render_pagina_publica(request, plantilla, seccion, contexto=None):
    datos = {
        "es_pagina_publica": True,
        "pagina_portada": seccion == "inicio",
        "seccion_actual": seccion,
        "redes_sociales": REDES_SOCIALES,
        "sitio_oficial": SITIO_OFICIAL,
    }
    if seccion in FOTO_POR_SECCION:
        datos["fotografia_seccion"] = FOTOS_GALERIA[FOTO_POR_SECCION[seccion]]
    if contexto:
        datos.update(contexto)
    return render(request, plantilla, datos)


def _comunicados_generales():
    return Comunicado.objects.filter(
        estado=Comunicado.Estado.PUBLICADO,
        destinatario=Comunicado.Destinatario.TODOS,
        mostrar_en_sitio_publico=True,
    )


def _noticias_destacadas():
    publicaciones_facebook, error_facebook = obtener_publicaciones_facebook()
    noticias = []

    for publicacion in publicaciones_facebook:
        contenido = _texto_publico(publicacion.message)
        if (
            not contenido
            and not publicacion.full_picture
            and not publicacion.permalink_url
        ):
            continue
        noticias.append(
            SimpleNamespace(
                tipo="Facebook",
                titulo="Publicación reciente",
                contenido=contenido,
                fecha=publicacion.created_time,
                imagen=publicacion.full_picture,
                url=publicacion.permalink_url,
                texto_enlace="Ver publicación en Facebook",
                descargar=False,
            )
        )

    comunicados = _registros_texto_limpio(
        _comunicados_generales()[:3], "titulo", "contenido"
    )
    for comunicado in comunicados:
        noticias.append(
            SimpleNamespace(
                tipo="Comunicado",
                titulo=comunicado.titulo,
                contenido=comunicado.contenido,
                fecha=comunicado.fecha_publicacion or comunicado.fecha_creacion,
                imagen="",
                url=comunicado.adjunto.url if comunicado.adjunto else "",
                texto_enlace="Descargar comunicado",
                descargar=True,
            )
        )

    noticias.sort(
        key=lambda noticia: noticia.fecha.date().toordinal() if noticia.fecha else 0,
        reverse=True,
    )
    return noticias[:6], error_facebook


def _gestiones_directorio():
    secciones = SeccionDirectorio.objects.prefetch_related("personas")
    return GestionDirectorio.objects.prefetch_related(
        Prefetch("secciones", queryset=secciones)
    )


def _directorio_publico():
    directorios = []
    for gestion in _gestiones_directorio():
        secciones = []
        for seccion in gestion.secciones.all():
            personas = [
                SimpleNamespace(
                    cargo=_texto_publico(persona.cargo),
                    nombre=_texto_publico(persona.nombre),
                    foto=persona.foto,
                )
                for persona in seccion.personas.all()
            ]
            secciones.append(
                SimpleNamespace(
                    nombre=_texto_publico(seccion.nombre),
                    descripcion=_texto_publico(seccion.descripcion),
                    foto=seccion.foto,
                    personas=personas,
                )
            )
        directorios.append(
            SimpleNamespace(
                nombre=_texto_publico(gestion.nombre),
                inicio_gestion=gestion.inicio_gestion,
                fin_gestion=gestion.fin_gestion,
                frente_ganador=_texto_publico(gestion.frente_ganador),
                foto=gestion.foto,
                secciones=secciones,
            )
        )
    return directorios


def pagina_principal(request):
    noticias_portada, error_noticias = _noticias_destacadas()
    return _render_pagina_publica(
        request,
        "pagina_principal/inicio.html",
        "inicio",
        {
            "fotografias_portada": FOTOS_GALERIA,
            "noticias_portada": noticias_portada,
            "error_noticias": error_noticias,
        },
    )


def pagina_historia(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/historia.html",
        "historia",
        {
            "historias": _registros_texto_limpio(
                Historia.objects.order_by("-fecha_actualizacion"),
                "titulo",
                "descripcion",
            )
        },
    )


def pagina_galeria(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/galeria.html",
        "galeria",
        {"fotografias": FOTOS_GALERIA},
    )


def pagina_noticias(request):
    publicaciones_facebook, error_facebook = obtener_publicaciones_facebook()
    return _render_pagina_publica(
        request,
        "pagina_principal/noticias.html",
        "noticias",
        {
            "publicaciones_facebook": publicaciones_facebook,
            "error_facebook": error_facebook,
            "comunicados": _registros_texto_limpio(
                _comunicados_generales()[:3], "titulo", "contenido"
            )
        },
    )


def pagina_presidentes(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/presidentes.html",
        "presidentes",
        {
            "presidentes": _registros_texto_limpio(
                Presidente.objects.all(), "nombre", "periodo", "descripcion"
            )
        },
    )


def pagina_personajes(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/personajes.html",
        "personajes",
        {
            "personajes": _registros_texto_limpio(
                Personaje.objects.all(), "nombre", "historia"
            )
        },
    )


def pagina_conjuntos(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/conjuntos.html",
        "conjuntos",
        {
            "conjuntos": _registros_texto_limpio(
                Conjunto.objects.all(), "nombre", "historia"
            )
        },
    )


def pagina_bloques(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/bloques.html",
        "bloques",
        {
            "bloques": _registros_texto_limpio(
                Bloque.objects.filter(habilitado=True), "nombre", "descripcion"
            )
        },
    )


def pagina_cancionero(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/cancionero.html",
        "cancionero",
        {
            "canciones": _registros_texto_limpio(
                Cancion.objects.filter(habilitada=True), "titulo", "autor"
            )
        },
    )


def pagina_detalle_cancion(request, id: int):
    cancion = get_object_or_404(Cancion, pk=id, habilitada=True)
    letra_html = bleach.clean(
        cancion.letra,
        tags=[
            "p", "div", "br", "strong", "b", "em", "i", "u", "s", "a", "ul", "ol",
            "li", "h1", "h2", "h3", "h4", "blockquote",
        ],
        attributes={"a": ["href", "title"]},
        protocols=["http", "https", "mailto"],
        strip=True,
    )
    return render(request, "pagina_principal/cancion_detalle.html", {
        "cancion": cancion,
        "letra_html": mark_safe(letra_html),
    })


def pagina_descargas(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/descargas.html",
        "descargas",
        {
            "descargas": _registros_texto_limpio(
                Descarga.objects.all(), "nombre", "descripcion"
            )
        },
    )


def pagina_comunicados(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/comunicados.html",
        "comunicados",
        {
            "comunicados": _registros_texto_limpio(
                _comunicados_generales(), "titulo", "contenido"
            )
        },
    )


def pagina_directorio(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/directorio.html",
        "directorio",
        {"directorios": _directorio_publico()},
    )


def pagina_contacto(request):
    return _render_pagina_publica(
        request,
        "pagina_principal/contacto.html",
        "contacto",
        {"contacto_oficial": CONTACTO_OFICIAL},
    )


def _leer_formulario(request):
    return {
        "titulo": (request.POST.get("titulo") or "").strip(),
        "descripcion": _limpiar_descripcion(request.POST.get("descripcion") or ""),
    }


def _limpiar_descripcion(contenido):
    return bleach.clean(
        contenido,
        tags=[
            "p", "br", "strong", "b", "em", "i", "u", "s", "a",
            "ul", "ol", "li", "h1", "h2", "h3", "h4", "blockquote",
            "img",
        ],
        attributes={"a": ["href", "title", "target"], "img": ["src", "alt", "width", "height"]},
        protocols=["http", "https", "mailto"],
        strip=True,
    ).strip()


def _validar(datos):
    if not datos["titulo"]:
        return "El título es obligatorio."
    if not datos["descripcion"]:
        return "La descripción es obligatoria."
    return None


@role_required("administrador", "supervisor", "preventista")
@require_http_methods(["POST"])
@csrf_protect
def subir_imagen(request):
    imagen = request.FILES.get("imagen")
    if not imagen or not (imagen.content_type or "").startswith("image/"):
        return JsonResponse({"error": "Selecciona una imagen válida."}, status=400)
    if imagen.size > 5 * 1024 * 1024:
        return JsonResponse({"error": "La imagen no puede superar los 5 MB."}, status=400)

    nombre = default_storage.save(f"inicio/editor/{imagen.name}", imagen)
    return JsonResponse({"url": default_storage.url(nombre)})


@role_required("administrador", "supervisor", "preventista")
def listar_presentaciones(request):
    q = (request.GET.get("q") or "").strip()
    presentaciones = Presentacion.objects.all()
    if q:
        presentaciones = presentaciones.filter(
            Q(titulo__icontains=q) | Q(descripcion__icontains=q)
        )

    paginator = Paginator(presentaciones, 15)
    try:
        page_obj = paginator.page(request.GET.get("page", 1))
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        "inicio/inicio.html",
        {
            "presentaciones": page_obj.object_list,
            "page_obj": page_obj,
            "paginator": paginator,
            "q": q,
            "total_general": Presentacion.objects.count(),
            "total_con_foto": Presentacion.objects.exclude(foto="").count(),
            "total_sin_foto": Presentacion.objects.filter(foto="").count(),
        },
    )


@role_required("administrador", "supervisor", "preventista")
@require_http_methods(["GET", "POST"])
def crear_presentacion(request):
    if request.method == "GET":
        return render(request, "inicio/crud/crear.html")

    datos = _leer_formulario(request)
    error = _validar(datos)
    if error:
        messages.error(request, error)
        return render(request, "inicio/crud/crear.html", {"datos": datos})

    presentacion = Presentacion.objects.create(
        creado_por=request.user,
        foto=request.FILES.get("foto"),
        **datos,
    )
    messages.success(request, f"Contenido {presentacion.titulo} creado correctamente.")
    return redirect("listar_presentaciones")


@role_required("administrador", "supervisor", "preventista")
def detalle_presentacion(request, id: int):
    presentacion = get_object_or_404(Presentacion, pk=id)
    return render(request, "inicio/crud/detalle.html", {"presentacion": presentacion})


@role_required("administrador", "supervisor", "preventista")
@require_http_methods(["GET", "POST"])
def editar_presentacion(request, id: int):
    presentacion = get_object_or_404(Presentacion, pk=id)
    if request.method == "GET":
        return render(request, "inicio/crud/editar.html", {"presentacion": presentacion})

    datos = _leer_formulario(request)
    error = _validar(datos)
    if error:
        messages.error(request, error)
        return render(
            request,
            "inicio/crud/editar.html",
            {"presentacion": presentacion, "datos": datos},
        )

    presentacion.titulo = datos["titulo"]
    presentacion.descripcion = datos["descripcion"]
    if request.FILES.get("foto"):
        presentacion.foto = request.FILES["foto"]
    presentacion.save()
    messages.success(request, f"Contenido {presentacion.titulo} actualizado correctamente.")
    return redirect("listar_presentaciones")


@role_required("administrador")
@require_http_methods(["GET", "POST"])
def eliminar_presentacion(request, id: int):
    presentacion = get_object_or_404(Presentacion, pk=id)
    if request.method == "GET":
        return render(request, "inicio/crud/eliminar.html", {"presentacion": presentacion})

    titulo = presentacion.titulo
    presentacion.delete()
    messages.success(request, f"Contenido {titulo} eliminado.")
    return redirect("listar_presentaciones")
