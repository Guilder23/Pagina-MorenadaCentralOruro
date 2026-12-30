import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import resolve, reverse

from apps.bloques.models import Bloque
from apps.cancionero.models import Cancion
from apps.comunicados.models import Comunicado
from apps.conjuntos.models import Conjunto
from apps.descargas.models import Descarga
from apps.directorio.models import (
    GestionDirectorio,
    PersonaDirectorio,
    SeccionDirectorio,
)
from apps.historia.models import Historia
from apps.inicio.facebook import obtener_publicaciones_facebook
from apps.personajes.models import Personaje
from apps.presidentes.models import Presidente


class FacebookFeedTests(TestCase):
    @override_settings(
        FACEBOOK_PAGE_ID="123456",
        FACEBOOK_PAGE_ACCESS_TOKEN="private-token",
        FACEBOOK_GRAPH_VERSION="v25.0",
        FACEBOOK_POST_LIMIT="5",
    )
    @patch("apps.inicio.facebook.urlopen")
    def test_obtiene_publicaciones_sin_incluir_el_token_en_la_url(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(
            json.dumps(
                {
                    "data": [
                        {
                            "message": "Carnaval de Oruro",
                            "created_time": "2026-02-10T12:30:00+0000",
                            "permalink_url": "https://www.facebook.com/page/posts/1",
                            "full_picture": "https://scontent.xx.fbcdn.net/photo.jpg",
                        }
                    ]
                }
            ).encode()
        )

        posts, error = obtener_publicaciones_facebook()

        self.assertFalse(error)
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].message, "Carnaval de Oruro")
        self.assertEqual(posts[0].permalink_url, "https://www.facebook.com/page/posts/1")
        self.assertEqual(posts[0].full_picture, "https://scontent.xx.fbcdn.net/photo.jpg")
        request = mock_urlopen.call_args.args[0]
        self.assertNotIn("private-token", request.full_url)
        self.assertEqual(request.get_header("Authorization"), "Bearer private-token")
        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 5)

    @override_settings(
        FACEBOOK_PAGE_ID="123456",
        FACEBOOK_PAGE_ACCESS_TOKEN="private-token",
        FACEBOOK_GRAPH_VERSION="v25.0",
        FACEBOOK_POST_LIMIT="5",
    )
    @patch("apps.inicio.facebook.urlopen", side_effect=URLError("unavailable"))
    def test_error_de_graph_api_se_reporta_sin_interrumpir_la_pagina(self, _mock_urlopen):
        posts, error = obtener_publicaciones_facebook()

        self.assertEqual(posts, [])
        self.assertTrue(error)


class PaginaPrincipalTests(TestCase):
    @patch(
        "apps.inicio.views.obtener_publicaciones_facebook",
        return_value=([], False),
    )
    def test_pagina_principal_es_publica_y_enlaza_a_sus_secciones(
        self, _mock_facebook
    ):
        response = self.client.get(reverse("pagina_principal"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Morenada Central")
        self.assertContains(response, reverse("pagina_historia"))
        self.assertContains(response, reverse("pagina_galeria"))
        self.assertContains(response, reverse("pagina_presidentes"))
        self.assertContains(response, reverse("pagina_comunicados"))
        self.assertNotContains(response, reverse("pagina_bloques"))
        self.assertContains(response, "Redes sociales oficiales")
        self.assertContains(response, reverse("consulta"))
        self.assertNotContains(response, "Gestión de danzarines")
        self.assertContains(response, 'class="header-social"')
        self.assertContains(response, 'class="fab fa-facebook-f"')
        self.assertContains(response, 'class="fab fa-instagram"')
        self.assertContains(response, 'class="fab fa-tiktok"')
        self.assertContains(response, 'class="fab fa-youtube"')
        self.assertNotContains(response, "fa-id-card")
        self.assertNotContains(response, "fa-user-shield")
        self.assertEqual(response.content.count(b'data-index-slide'), 11)
        self.assertEqual(response.content.count(b'home-index-feature-icon'), 11)
        self.assertNotContains(response, "home-index-number")
        self.assertNotContains(response, 'data-index-toggle')
        self.assertContains(response, 'data-index-controls')
        self.assertContains(response, 'data-index-previous')
        self.assertContains(response, 'data-index-next')

    def test_contacto_muestra_iconos_de_marca_en_sus_redes(self):
        response = self.client.get(reverse("pagina_contacto"))

        self.assertEqual(response.content.count(b'class="contact-social-link"'), 4)
        self.assertContains(response, 'class="fab fa-facebook-f"')
        self.assertContains(response, 'class="fab fa-instagram"')
        self.assertContains(response, 'class="fab fa-tiktok"')
        self.assertContains(response, 'class="fab fa-youtube"')

    def test_cancionero_no_muestra_el_rotulo_repertorio(self):
        response = self.client.get(reverse("pagina_cancionero"))

        self.assertNotContains(response, "Repertorio")

    @patch(
        "apps.inicio.views.obtener_publicaciones_facebook",
        return_value=([], False),
    )
    def test_portada_muestra_cinco_fotos_sin_bibliografia_superpuesta(
        self, _mock_facebook
    ):
        response = self.client.get(reverse("pagina_principal"))

        self.assertEqual(response.content.count(b'data-cover-slide="true"'), 5)
        self.assertNotContains(response, "Archivo visual")
        self.assertNotContains(response, "Foto:")
        self.assertNotContains(response, "CC BY 2.0")
        self.assertNotContains(response, "cover-ring")

    @patch("apps.inicio.views.obtener_publicaciones_facebook")
    def test_inicio_muestra_noticias_en_un_carrusel(self, mock_facebook):
        mock_facebook.return_value = (
            [
                SimpleNamespace(
                    message="Una noticia de Facebook.",
                    created_time=None,
                    permalink_url="https://www.facebook.com/page/posts/3",
                    full_picture="",
                )
            ],
            False,
        )
        Comunicado.objects.create(
            titulo="Aviso institucional",
            contenido="Información pública reciente.",
            estado=Comunicado.Estado.PUBLICADO,
            destinatario=Comunicado.Destinatario.TODOS,
            mostrar_en_sitio_publico=True,
        )

        response = self.client.get(reverse("pagina_principal"))

        self.assertContains(response, 'data-news-carousel')
        self.assertContains(response, "Una noticia de Facebook.")
        self.assertContains(response, "Aviso institucional")
        self.assertContains(response, "Noticia 1 de 2")
        self.assertContains(response, reverse("pagina_noticias"))

    def test_galeria_conserva_creditos_y_licencias(self):
        response = self.client.get(reverse("pagina_galeria"))

        self.assertContains(response, "Fotografía:")
        self.assertContains(response, "CC BY 2.0")

    def test_pagina_historia_muestra_contenido_institucional_existente(self):
        historia = Historia.objects.create(
            titulo="Nuestro legado",
            descripcion="<p>Una&nbsp; trayectoria compartida.</p>",
        )
        historia.foto.name = "historia/archivo-historico.jpg"
        historia.save(update_fields=["foto"])
        Conjunto.objects.create(
            orden=1,
            nombre="Conjunto Central",
            historia="Parte de nuestra tradición.",
        )

        response = self.client.get(reverse("pagina_historia"))

        self.assertContains(response, "<h1>Historia</h1>", html=True)
        self.assertNotContains(response, "Memoria institucional")
        self.assertContains(response, "Relatos y antecedentes")
        self.assertContains(response, "Una trayectoria compartida.")
        self.assertContains(response, 'src="/media/historia/archivo-historico.jpg"')
        self.assertContains(response, "Fotografía que acompaña el relato: Nuestro legado")
        self.assertNotContains(response, "nbsp;")
        self.assertNotContains(response, "Conjunto Central")

    def test_pagina_historia_muestra_el_final_de_relatos_largos(self):
        Historia.objects.create(
            titulo="Relato extenso",
            descripcion=f"{'A' * 3100}FIN DEL RELATO",
        )

        response = self.client.get(reverse("pagina_historia"))

        self.assertContains(response, "FIN DEL RELATO")

    @patch(
        "apps.inicio.views.obtener_publicaciones_facebook",
        return_value=([], False),
    )
    def test_paginas_institucionales_tienen_rutas_independientes(self, _mock_facebook):
        paginas = {
            "pagina_historia": "Historia",
            "pagina_galeria": "Galería",
            "pagina_noticias": "Noticias",
            "pagina_presidentes": "Presidentes",
            "pagina_personajes": "Personajes",
            "pagina_conjuntos": "Conjuntos",
            "pagina_bloques": "Bloques",
            "pagina_cancionero": "Cancionero",
            "pagina_descargas": "Descargas",
            "pagina_comunicados": "Comunicados",
            "pagina_directorio": "Directorio",
            "pagina_contacto": "Contacto",
        }

        for nombre_url, titulo in paginas.items():
            with self.subTest(pagina=nombre_url):
                response = self.client.get(reverse(nombre_url))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, titulo)
                self.assertNotContains(response, 'class="page-section-mark"')

    def test_descargas_no_muestra_rotulo_biblioteca_digital(self):
        response = self.client.get(reverse("pagina_descargas"))

        self.assertNotContains(response, "Biblioteca digital")

    @patch(
        "apps.inicio.views.obtener_publicaciones_facebook",
        return_value=([], False),
    )
    def test_footer_muestra_copyright_sin_creditos_fotograficos(
        self, _mock_facebook
    ):
        response = self.client.get(reverse("pagina_principal"))

        self.assertContains(response, 'class="footer-logo"')
        self.assertContains(response, "Fraternidad Morenada Central")
        self.assertContains(response, ">Sitio oficial</a>")
        self.assertContains(response, ">Área fraterna</a>")
        self.assertNotContains(response, 'class="footer-location"')
        self.assertNotContains(response, "fa-globe-americas")
        self.assertNotContains(response, "fa-user-circle")
        self.assertNotContains(response, "Oruro - Bolivia")
        self.assertNotContains(response, "Fotografías:")
        self.assertNotContains(response, "Imágenes redimensionadas")

    @patch("apps.inicio.views.obtener_publicaciones_facebook")
    def test_noticias_muestra_publicaciones_facebook_y_conserva_comunicados(
        self, mock_facebook
    ):
        mock_facebook.return_value = (
            [
                SimpleNamespace(
                    message="Anuncio desde Facebook",
                    created_time=None,
                    permalink_url="https://www.facebook.com/page/posts/2",
                    full_picture="",
                )
            ],
            False,
        )
        Comunicado.objects.create(
            titulo="Aviso institucional",
            contenido="Información para todos.",
            estado=Comunicado.Estado.PUBLICADO,
            destinatario=Comunicado.Destinatario.TODOS,
            mostrar_en_sitio_publico=True,
        )

        response = self.client.get(reverse("pagina_noticias"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="facebook-page-identity"')
        self.assertContains(response, 'class="facebook-post"')
        self.assertContains(response, "Anuncio desde Facebook")
        self.assertContains(response, "Ver publicación original en Facebook")
        self.assertContains(response, "Aviso institucional")

    def test_paginas_identidad_y_fraternidad_fueron_retiradas(self):
        for ruta in ("/identidad/", "/fraternidad/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 404)

    def test_lista_interna_de_historias_mantiene_una_ruta_protegida(self):
        url = reverse("listar_historias")

        self.assertEqual(url, "/gestion/historias/")
        self.assertEqual(resolve(url).url_name, "listar_historias")

    def test_listados_de_gestion_conservan_rutas_separadas_de_las_paginas_publicas(self):
        listados = {
            "listar_historias": "/gestion/historias/",
            "listar_presidentes": "/gestion/presidentes/",
            "listar_personajes": "/gestion/personajes/",
            "listar_conjuntos": "/gestion/conjuntos/",
            "listar_bloques": "/gestion/bloques/",
            "listar_canciones": "/gestion/cancionero/",
            "listar_descargas": "/gestion/descargas/",
            "listar_comunicados": "/gestion/comunicados/",
            "listar_directorio": "/gestion/directorio/",
        }
        for nombre_url, ruta in listados.items():
            with self.subTest(ruta=ruta):
                self.assertEqual(reverse(nombre_url), ruta)
                self.assertEqual(resolve(ruta).url_name, nombre_url)

    def test_modulos_publicos_muestran_datos_registrados_y_ocultan_registros_inactivos(self):
        Presidente.objects.create(
            nombre="Presidencia de prueba",
            periodo="Periodo de prueba",
            descripcion="Registro institucional.",
        )
        Personaje.objects.create(nombre="Personaje de prueba", historia="Relato de prueba.")
        Conjunto.objects.create(nombre="Conjunto de prueba", historia="Historia de prueba.")
        Bloque.objects.create(nombre="Bloque habilitado")
        Bloque.objects.create(nombre="Bloque inhabilitado", habilitado=False)
        Cancion.objects.create(
            titulo="Canción habilitada",
            letra="Letra de prueba.",
            categoria="entrada",
        )
        Cancion.objects.create(
            titulo="Canción inhabilitada",
            letra="No publicar.",
            categoria="otro",
            habilitada=False,
        )
        Descarga.objects.create(
            nombre="Documento de prueba",
            descripcion="Documento institucional.",
            tipo="pdf",
        )
        gestion = GestionDirectorio.objects.create(
            nombre="Directorio de prueba",
            inicio_gestion="2026",
            fin_gestion="2028",
            frente_ganador="Central Por Siempre",
        )
        seccion = SeccionDirectorio.objects.create(
            gestion=gestion,
            nombre="Mesa directiva",
        )
        PersonaDirectorio.objects.create(
            seccion=seccion,
            cargo="Cargo de prueba",
            nombre="Persona de prueba",
        )
        SeccionDirectorio.objects.create(gestion=gestion, nombre="Cofradía")

        paginas = {
            "pagina_presidentes": ("Presidencia de prueba", None),
            "pagina_personajes": ("Personaje de prueba", None),
            "pagina_conjuntos": ("Conjunto de prueba", None),
            "pagina_bloques": ("Bloque habilitado", "Bloque inhabilitado"),
            "pagina_cancionero": ("Canción habilitada", "Canción inhabilitada"),
            "pagina_descargas": ("Documento de prueba", None),
            "pagina_directorio": ("Directorio de prueba", None),
        }
        for nombre_url, (contenido_visible, contenido_oculto) in paginas.items():
            with self.subTest(pagina=nombre_url):
                response = self.client.get(reverse(nombre_url))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, contenido_visible)
                if nombre_url == "pagina_presidentes":
                    self.assertContains(response, 'class="president-grid"')
                    self.assertContains(response, 'class="president-card"')
                    self.assertContains(response, 'class="president-period">Periodo de prueba</span>')
                    self.assertContains(response, 'class="president-card-placeholder"')
                if nombre_url == "pagina_personajes":
                    self.assertContains(response, 'class="character-timeline"')
                    self.assertContains(response, 'class="character-timeline-entry"')
                    self.assertContains(response, 'class="character-timeline-marker"')
                    self.assertContains(response, 'class="character-timeline-placeholder"')
                if nombre_url == "pagina_conjuntos":
                    self.assertContains(response, 'class="ensemble-grid"')
                    self.assertContains(response, 'class="ensemble-card"')
                    self.assertContains(response, 'class="ensemble-order">Orden 1</span>')
                    self.assertContains(response, 'class="ensemble-card-placeholder"')
                if nombre_url == "pagina_directorio":
                    self.assertContains(response, 'class="directory-term-header')
                    self.assertContains(response, "2026 – 2028")
                    self.assertContains(response, "Central Por Siempre")
                    self.assertContains(response, 'class="directory-person"')
                    self.assertContains(response, 'class="directory-person-placeholder"')
                    self.assertContains(response, 'class="directory-empty"')
                if contenido_oculto:
                    self.assertNotContains(response, contenido_oculto)

    def test_cancionero_abre_una_pagina_solo_con_la_letra_y_conserva_estofas(self):
        cancion = Cancion.objects.create(
            titulo="Promesas",
            letra="<p>I</p><p>Verso uno<br>Verso dos</p><p>II</p><p>Otra estrofa.</p>",
            categoria="otro",
            autor="Autor de prueba",
        )

        listado = self.client.get(reverse("pagina_cancionero"))
        self.assertContains(listado, reverse("pagina_detalle_cancion", args=[cancion.pk]))
        self.assertNotContains(listado, "Verso uno")
        self.assertContains(listado, 'id="song-search-input"')
        self.assertContains(listado, 'id="song-search-results"')
        self.assertContains(listado, 'role="combobox"')
        self.assertContains(listado, "data-search=")

        detalle = self.client.get(reverse("pagina_detalle_cancion", args=[cancion.pk]))

        self.assertEqual(detalle.status_code, 200)
        self.assertContains(detalle, "<p>I</p>", html=True)
        self.assertContains(detalle, "<p>Verso uno<br>Verso dos</p>", html=True)
        self.assertContains(detalle, "<p>II</p>", html=True)
        self.assertContains(detalle, 'class="song-author"')
        self.assertContains(detalle, "Autor de prueba")
        self.assertNotContains(detalle, "site-header")
        self.assertNotContains(detalle, "<audio")

    def test_detalle_publico_muestra_audio_guardado_o_enlazado(self):
        archivo = Cancion.objects.create(
            titulo="Audio guardado",
            letra="Letra.",
            categoria="otro",
            audio="cancionero/audios/audio-guardado.mp3",
        )
        enlace = Cancion.objects.create(
            titulo="Audio enlazado",
            letra="Letra.",
            categoria="otro",
            autor="Autor del audio",
            audio_url="https://example.com/cancion.mp3",
        )

        detalle_archivo = self.client.get(
            reverse("pagina_detalle_cancion", args=[archivo.pk])
        )
        detalle_enlace = self.client.get(
            reverse("pagina_detalle_cancion", args=[enlace.pk])
        )

        self.assertContains(detalle_archivo, '<audio class="song-audio"', html=False)
        self.assertContains(detalle_archivo, f'src="{archivo.audio.url}"')
        self.assertContains(detalle_archivo, "controls")
        self.assertContains(detalle_enlace, '<audio class="song-audio"', html=False)
        self.assertContains(detalle_enlace, 'src="https://example.com/cancion.mp3"')
        self.assertContains(detalle_enlace, "Autor del audio")
        self.assertContains(detalle_enlace, "Escuchar canción")
        self.assertContains(detalle_enlace, "controls")

    def test_detalle_publico_no_muestra_canciones_inhabilitadas_y_limpia_html(self):
        cancion = Cancion.objects.create(
            titulo="Letra segura",
            letra="<p>Estrofa.</p><script>alert(1)</script>",
            categoria="otro",
        )
        oculta = Cancion.objects.create(
            titulo="Canción privada",
            letra="No publicar.",
            categoria="otro",
            habilitada=False,
        )

        detalle = self.client.get(reverse("pagina_detalle_cancion", args=[cancion.pk]))

        self.assertContains(detalle, "<p>Estrofa.</p>", html=True)
        self.assertNotContains(detalle, "<script")
        self.assertEqual(
            self.client.get(reverse("pagina_detalle_cancion", args=[oculta.pk])).status_code,
            404,
        )

    def test_comunicados_publicos_omiten_avisos_por_bloque_y_borradores(self):
        bloque = Bloque.objects.create(nombre="Bloque reservado")
        Comunicado.objects.create(
            titulo="Aviso general",
            contenido="Información general.",
            estado=Comunicado.Estado.PUBLICADO,
            destinatario=Comunicado.Destinatario.TODOS,
            mostrar_en_sitio_publico=True,
        )
        Comunicado.objects.create(
            titulo="Aviso del bloque",
            contenido="Información para el bloque.",
            estado=Comunicado.Estado.PUBLICADO,
            destinatario=Comunicado.Destinatario.BLOQUE,
            bloque=bloque,
        )
        Comunicado.objects.create(
            titulo="Aviso sin aprobar para el sitio",
            contenido="Dirigido a todos, pero no público.",
            estado=Comunicado.Estado.PUBLICADO,
            destinatario=Comunicado.Destinatario.TODOS,
        )
        Comunicado.objects.create(
            titulo="Borrador interno",
            contenido="Aún no publicado.",
            estado=Comunicado.Estado.BORRADOR,
            destinatario=Comunicado.Destinatario.TODOS,
            mostrar_en_sitio_publico=True,
        )

        response = self.client.get(reverse("pagina_comunicados"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aviso general")
        self.assertNotContains(response, "Aviso del bloque")
        self.assertNotContains(response, "Aviso sin aprobar para el sitio")
        self.assertNotContains(response, "Borrador interno")

    @patch(
        "apps.inicio.views.obtener_publicaciones_facebook",
        return_value=([], False),
    )
    def test_pagina_principal_no_muestra_el_panel_interno_a_usuarios_con_sesion(
        self, _mock_facebook
    ):
        user = get_user_model().objects.create_user(
            username="fraterno",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("pagina_principal"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "navbar-toggle")
        self.assertNotContains(response, "con-sidebar")

    def test_consulta_de_habilitacion_conserva_su_pagina_publica(self):
        response = self.client.get(reverse("consulta"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Consulta tu estado de habilitación")
