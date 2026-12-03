from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Empleado, HorarioEmpleado, Negocio, PerfilDueno, Servicio


class EmpleadosTests(TestCase):
    def setUp(self):
        self.negocio = Negocio.objects.create(nombre="Barbería A")
        self.otro_negocio = Negocio.objects.create(nombre="Barbería B")
        self.user = User.objects.create_user("dueno", password="x")
        PerfilDueno.objects.create(usuario=self.user, negocio=self.negocio)
        self.client.force_login(self.user)

    def test_lista_muestra_solo_empleados_del_negocio(self):
        Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        Empleado.objects.create(negocio=self.otro_negocio, nombre="Intruso")
        respuesta = self.client.get(reverse("agenda:empleados"))
        self.assertContains(respuesta, "Ana")
        self.assertNotContains(respuesta, "Intruso")

    def test_no_puede_editar_empleado_de_otro_negocio(self):
        ajeno = Empleado.objects.create(negocio=self.otro_negocio, nombre="Ajeno")
        respuesta = self.client.get(
            reverse("agenda:empleado_editar", args=[ajeno.pk])
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_crear_empleado_asigna_negocio(self):
        servicio = Servicio.objects.create(
            negocio=self.negocio, nombre="Corte", duracion_min=30, precio=100
        )
        respuesta = self.client.post(
            reverse("agenda:empleado_nuevo"),
            {"nombre": "Luis", "activo": "on", "servicios": [servicio.pk]},
        )
        self.assertEqual(respuesta.status_code, 302)
        empleado = Empleado.objects.get(nombre="Luis")
        self.assertEqual(empleado.negocio, self.negocio)
        self.assertIn(servicio, empleado.servicios.all())

    def test_horario_rechaza_salida_menor(self):
        empleado = Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        respuesta = self.client.post(
            reverse("agenda:empleado_horario", args=[empleado.pk]),
            {
                "dia_0-trabaja": "on",
                "dia_0-hora_entrada": "18:00",
                "dia_0-hora_salida": "10:00",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(HorarioEmpleado.objects.filter(empleado=empleado).exists())

    def test_horario_guarda_dias_marcados(self):
        empleado = Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        respuesta = self.client.post(
            reverse("agenda:empleado_horario", args=[empleado.pk]),
            {
                "dia_0-trabaja": "on",
                "dia_0-hora_entrada": "10:00",
                "dia_0-hora_salida": "18:00",
                "dia_1-trabaja": "on",
                "dia_1-hora_entrada": "10:00",
                "dia_1-hora_salida": "14:00",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(HorarioEmpleado.objects.filter(empleado=empleado).count(), 2)
    
    def test_horario_guardado_se_muestra_marcado_al_reabrir(self):
        empleado = Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        # Guardar lunes 10:00-18:00
        self.client.post(
            reverse("agenda:empleado_horario", args=[empleado.pk]),
            {
                "dia_0-trabaja": "on",
                "dia_0-hora_entrada": "10:00",
                "dia_0-hora_salida": "18:00",
            },
        )
        # Reabrir la pantalla: el checkbox del lunes debe venir marcado
        respuesta = self.client.get(
            reverse("agenda:empleado_horario", args=[empleado.pk])
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'name="dia_0-trabaja"')
        # El input del lunes debe tener checked
        html = respuesta.content.decode()
        import re
        match = re.search(r'<input[^>]*name="dia_0-trabaja"[^>]*>', html)
        self.assertIsNotNone(match, "No se encontró el checkbox del lunes")
        self.assertIn("checked", match.group(0))