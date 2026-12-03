from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Negocio, PerfilDueno, Servicio

CLAVE = "clave-segura-123"


class ServiciosTests(TestCase):
    def setUp(self):
        Usuario = get_user_model()
        self.negocio = Negocio.objects.create(nombre="Barbería Uno")
        self.otro_negocio = Negocio.objects.create(nombre="Barbería Dos")
        dueno = Usuario.objects.create_user("dueno1", password=CLAVE)
        PerfilDueno.objects.create(usuario=dueno, negocio=self.negocio)
        self.corte = Servicio.objects.create(
            negocio=self.negocio, nombre="Corte", duracion_min=30, precio=100
        )
        self.tinte = Servicio.objects.create(
            negocio=self.otro_negocio, nombre="Tinte", duracion_min=90, precio=450
        )
        self.client.login(username="dueno1", password=CLAVE)

    def datos(self, **overrides):
        datos = {
            "nombre": "Barba",
            "duracion_min": 20,
            "precio": 80,
            "color": "#4A90D9",
        }
        datos.update(overrides)
        return datos

    def test_sin_sesion_redirige_al_acceso(self):
        self.client.logout()
        resp = self.client.get(reverse("agenda:servicios"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp.url)

    def test_lista_muestra_solo_mis_servicios(self):
        resp = self.client.get(reverse("agenda:servicios"))
        self.assertContains(resp, "Corte")
        self.assertNotContains(resp, "Tinte")

    def test_lista_vacia_muestra_mensaje(self):
        self.corte.delete()
        resp = self.client.get(reverse("agenda:servicios"))
        self.assertContains(resp, "Todavía no tienes servicios")

    def test_crear_servicio_valido(self):
        resp = self.client.post(
            reverse("agenda:servicio_nuevo"), self.datos(), follow=True
        )
        self.assertRedirects(resp, reverse("agenda:servicios"))
        self.assertContains(resp, "Servicio guardado.")
        barba = Servicio.objects.get(nombre="Barba")
        self.assertEqual(barba.negocio, self.negocio)
        self.assertEqual(barba.duracion_min, 20)

    def test_el_servicio_se_crea_en_mi_negocio_aunque_el_formulario_diga_otro(self):
        self.client.post(
            reverse("agenda:servicio_nuevo"),
            self.datos(negocio=self.otro_negocio.pk),
        )
        self.assertEqual(Servicio.objects.get(nombre="Barba").negocio, self.negocio)

    def test_nombre_repetido_se_rechaza_sin_importar_mayusculas(self):
        resp = self.client.post(
            reverse("agenda:servicio_nuevo"), self.datos(nombre="corte")
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ya tienes un servicio con ese nombre.")
        self.assertEqual(Servicio.objects.filter(negocio=self.negocio).count(), 1)

    def test_mismo_nombre_en_otro_negocio_si_se_permite(self):
        resp = self.client.post(
            reverse("agenda:servicio_nuevo"), self.datos(nombre="Tinte")
        )
        self.assertRedirects(resp, reverse("agenda:servicios"))

    def test_duracion_cero_se_rechaza(self):
        resp = self.client.post(
            reverse("agenda:servicio_nuevo"), self.datos(duracion_min="0")
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Servicio.objects.filter(nombre="Barba").exists())

    def test_precio_negativo_se_rechaza(self):
        resp = self.client.post(
            reverse("agenda:servicio_nuevo"), self.datos(precio="-5")
        )
        self.assertContains(resp, "El precio no puede ser negativo.")
        self.assertFalse(Servicio.objects.filter(nombre="Barba").exists())

    def test_editar_servicio_propio(self):
        url = reverse("agenda:servicio_editar", args=[self.corte.pk])
        resp = self.client.post(
            url, self.datos(nombre="Corte clásico", duracion_min="40", precio="120")
        )
        self.assertRedirects(resp, reverse("agenda:servicios"))
        self.corte.refresh_from_db()
        self.assertEqual(self.corte.nombre, "Corte clásico")
        self.assertEqual(self.corte.duracion_min, 40)

    def test_editar_sin_cambiar_el_nombre_no_choca_consigo_mismo(self):
        url = reverse("agenda:servicio_editar", args=[self.corte.pk])
        resp = self.client.post(url, self.datos(nombre="Corte", precio="110"))
        self.assertRedirects(resp, reverse("agenda:servicios"))

    def test_no_se_puede_editar_servicio_de_otro_negocio(self):
        url = reverse("agenda:servicio_editar", args=[self.tinte.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, self.datos()).status_code, 404)
        self.tinte.refresh_from_db()
        self.assertEqual(self.tinte.nombre, "Tinte")

    def test_desactivar_y_activar(self):
        url = reverse("agenda:servicio_alternar", args=[self.corte.pk])
        self.client.post(url)
        self.corte.refresh_from_db()
        self.assertFalse(self.corte.activo)
        self.client.post(url)
        self.corte.refresh_from_db()
        self.assertTrue(self.corte.activo)

    def test_no_se_puede_alternar_servicio_de_otro_negocio(self):
        url = reverse("agenda:servicio_alternar", args=[self.tinte.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.tinte.refresh_from_db()
        self.assertTrue(self.tinte.activo)

    def test_alternar_solo_acepta_post(self):
        url = reverse("agenda:servicio_alternar", args=[self.corte.pk])
        self.assertEqual(self.client.get(url).status_code, 405)