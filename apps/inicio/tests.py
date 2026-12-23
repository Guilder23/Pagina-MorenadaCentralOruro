from django.contrib.auth import get_user_model
from django.test import TestCase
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
from apps.personajes.models import Personaje
from apps.presidentes.models import Presidente


class PaginaPrincipalTests(TestCase):
    def test_pagina_principal_es_publica_y_enlaza_a_sus_secciones(self):
        response = self.client.get(reverse("pagina_principal"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Morenada Central")
        self.assertContains(response, reverse("pagina_historia"))
        self.assertContains(response, reverse("pagina_galeria"))
        self.assertContains(response, reverse("pagina_presidentes"))
        self.assertContains(response, reverse("pagina_comunicados"))
        self.assertContains(response, "Redes sociales oficiales")
        self.assertContains(response, reverse("consulta"))
        self.assertNotContains(response, "Gestión de danzarines")

    def test_portada_muestra_cinco_fotos_con_creditos_de_licencia(self):
        response = self.client.get(reverse("pagina_principal"))

        self.assertEqual(response.content.count(b'data-cover-slide="true"'), 5)
        self.assertContains(response, "CC BY 2.0")
        self.assertNotContains(response, "cover-ring")

    def test_pagina_historia_muestra_contenido_institucional_existente(self):
        Historia.objects.create(
            titulo="Nuestro legado",
            descripcion="<p>Una&nbsp; trayectoria compartida.</p>",
        )
        Conjunto.objects.create(
            orden=1,
            nombre="Conjunto Central",
            historia="Parte de nuestra tradición.",
        )

        response = self.client.get(reverse("pagina_historia"))

        self.assertContains(response, "Una trayectoria compartida.")
        self.assertNotContains(response, "nbsp;")
        self.assertNotContains(response, "Conjunto Central")

    def test_paginas_institucionales_tienen_rutas_independientes(self):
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
        gestion = GestionDirectorio.objects.create(nombre="Directorio de prueba")
        seccion = SeccionDirectorio.objects.create(
            gestion=gestion,
            nombre="Mesa directiva",
        )
        PersonaDirectorio.objects.create(
            seccion=seccion,
            cargo="Cargo de prueba",
            nombre="Persona de prueba",
        )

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

        detalle = self.client.get(reverse("pagina_detalle_cancion", args=[cancion.pk]))

        self.assertEqual(detalle.status_code, 200)
        self.assertContains(detalle, "<p>I</p>", html=True)
        self.assertContains(detalle, "<p>Verso uno<br>Verso dos</p>", html=True)
        self.assertContains(detalle, "<p>II</p>", html=True)
        self.assertNotContains(detalle, "site-header")
        self.assertNotContains(detalle, "<audio")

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

    def test_pagina_principal_no_muestra_el_panel_interno_a_usuarios_con_sesion(self):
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
