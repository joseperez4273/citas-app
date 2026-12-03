from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Negocio, PerfilDueno

CLAVE = "clave-segura-123"


class InicioTests(TestCase):
    def setUp(self):
        Usuario = get_user_model()
        self.negocio = Negocio.objects.create(nombre="Barbería Uno")
        self.otro_negocio = Negocio.objects.create(nombre="Barbería Dos")
        self.dueno = Usuario.objects.create_user("dueno1", password=CLAVE)
        PerfilDueno.objects.create(usuario=self.dueno, negocio=self.negocio)
        self.suelto = Usuario.objects.create_user("suelto", password=CLAVE)

    def test_sin_sesion_redirige_al_acceso(self):
        resp = self.client.get(reverse("agenda:inicio"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp.url)

    def test_usuario_sin_negocio_recibe_403(self):
        self.client.login(username="suelto", password=CLAVE)
        resp = self.client.get(reverse("agenda:inicio"))
        self.assertEqual(resp.status_code, 403)

    def test_dueno_ve_su_negocio_y_no_el_de_otro(self):
        self.client.login(username="dueno1", password=CLAVE)
        resp = self.client.get(reverse("agenda:inicio"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Barbería Uno")
        self.assertNotContains(resp, "Barbería Dos")

    def test_acceso_correcto_lleva_al_inicio(self):
        resp = self.client.post(
            reverse("login"), {"username": "dueno1", "password": CLAVE}
        )
        self.assertRedirects(resp, reverse("agenda:inicio"))

    def test_acceso_incorrecto_muestra_error(self):
        resp = self.client.post(
            reverse("login"), {"username": "dueno1", "password": "mal"}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Usuario o contraseña incorrectos")

    def test_salir_cierra_la_sesion(self):
        self.client.login(username="dueno1", password=CLAVE)
        self.client.post(reverse("logout"))
        resp = self.client.get(reverse("agenda:inicio"))
        self.assertEqual(resp.status_code, 302)