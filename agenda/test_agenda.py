from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Cita,
    Cliente,
    Empleado,
    HorarioEmpleado,
    Negocio,
    PerfilDueno,
    Servicio,
)


class AgendaTests(TestCase):
    def setUp(self):
        self.negocio = Negocio.objects.create(
            nombre="Barbería A", zona_horaria="America/Mexico_City"
        )
        self.otro_negocio = Negocio.objects.create(nombre="Barbería B")
        self.user = User.objects.create_user("dueno", password="x")
        PerfilDueno.objects.create(usuario=self.user, negocio=self.negocio)
        self.client.force_login(self.user)

        self.servicio = Servicio.objects.create(
            negocio=self.negocio, nombre="Corte", duracion_min=30, precio=100
        )
        self.empleado = Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        self.empleado.servicios.add(self.servicio)
        self.fecha = date(2026, 12, 7)  # lunes
        HorarioEmpleado.objects.create(
            empleado=self.empleado,
            dia_semana=self.fecha.weekday(),
            hora_entrada=time(10, 0),
            hora_salida=time(14, 0),
        )

    def _url_agenda(self):
        return (
            reverse("agenda:agenda_dia")
            + f"?fecha={self.fecha.isoformat()}"
            + f"&empleado={self.empleado.pk}"
            + f"&servicio={self.servicio.pk}"
        )

    def _datos_post(self, inicio="10:00", **overrides):
        datos = {
            "empleado": self.empleado.pk,
            "servicio": self.servicio.pk,
            "fecha": self.fecha.isoformat(),
            "inicio": inicio,
            "cliente_nombre": "Cliente",
            "cliente_telefono": "5550000000",
        }
        datos.update(overrides)
        return datos

    def test_agenda_muestra_huecos_libres(self):
        respuesta = self.client.get(self._url_agenda())
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(len(respuesta.context["huecos"]) >= 1)

    def test_agenda_no_muestra_empleados_de_otro_negocio(self):
        Empleado.objects.create(negocio=self.otro_negocio, nombre="Intruso")
        respuesta = self.client.get(self._url_agenda())
        nombres = [e.nombre for e in respuesta.context["empleados"]]
        self.assertNotIn("Intruso", nombres)

    def test_crear_cita_reutiliza_cliente_por_telefono(self):
        existente = Cliente.objects.create(
            negocio=self.negocio, nombre="Viejo", telefono="5551234567"
        )
        respuesta = self.client.post(
            reverse("agenda:cita_nueva"),
            self._datos_post(
                "10:00",
                cliente_nombre="Nuevo nombre",
                cliente_telefono="5551234567",
            ),
        )
        self.assertEqual(respuesta.status_code, 302)
        cita = Cita.objects.get()
        self.assertEqual(cita.cliente, existente)
        self.assertEqual(cita.origen, Cita.Origen.MANUAL)

    def test_crear_cita_fuera_de_horario_falla(self):
        respuesta = self.client.post(
            reverse("agenda:cita_nueva"), self._datos_post("15:00")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Cita.objects.exists())

    def test_crear_cita_en_horario_ocupado_falla(self):
        tz = ZoneInfo(self.negocio.zona_horaria)
        inicio = datetime.combine(self.fecha, time(10, 0), tzinfo=tz)
        cliente = Cliente.objects.create(
            negocio=self.negocio, nombre="Ocupado", telefono="5550000009"
        )
        Cita.objects.create(
            negocio=self.negocio,
            cliente=cliente,
            empleado=self.empleado,
            servicio=self.servicio,
            inicio=inicio,
            fin=inicio + timedelta(minutes=30),
            precio=100,
        )
        respuesta = self.client.post(
            reverse("agenda:cita_nueva"), self._datos_post("10:00")
        )
        self.assertEqual(respuesta.status_code, 200)
        # Solo existe la cita que ya estaba
        self.assertEqual(Cita.objects.count(), 1)

    def test_cancelar_cita_libera_horario(self):
        tz = ZoneInfo(self.negocio.zona_horaria)
        inicio = datetime.combine(self.fecha, time(10, 0), tzinfo=tz)
        cliente = Cliente.objects.create(
            negocio=self.negocio, nombre="Cliente", telefono="5550000001"
        )
        cita = Cita.objects.create(
            negocio=self.negocio,
            cliente=cliente,
            empleado=self.empleado,
            servicio=self.servicio,
            inicio=inicio,
            fin=inicio + timedelta(minutes=30),
            precio=100,
        )
        respuesta = self.client.get(self._url_agenda())
        horas = [h.strftime("%H:%M") for h in respuesta.context["huecos"]]
        self.assertNotIn("10:00", horas)

        respuesta = self.client.post(
            reverse("agenda:cita_cambiar_estado", args=[cita.pk]),
            {"estado": "cancelada"},
        )
        self.assertEqual(respuesta.status_code, 302)

        respuesta = self.client.get(self._url_agenda())
        horas = [h.strftime("%H:%M") for h in respuesta.context["huecos"]]
        self.assertIn("10:00", horas)

    def test_mover_cita_a_hueco_libre(self):
        tz = ZoneInfo(self.negocio.zona_horaria)
        inicio = datetime.combine(self.fecha, time(10, 0), tzinfo=tz)
        cliente = Cliente.objects.create(
            negocio=self.negocio, nombre="Cliente", telefono="5550000002"
        )
        cita = Cita.objects.create(
            negocio=self.negocio,
            cliente=cliente,
            empleado=self.empleado,
            servicio=self.servicio,
            inicio=inicio,
            fin=inicio + timedelta(minutes=30),
            precio=100,
        )
        respuesta = self.client.post(
            reverse("agenda:cita_mover", args=[cita.pk]),
            {"fecha": self.fecha.isoformat(), "inicio": "11:00"},
        )
        self.assertEqual(respuesta.status_code, 302)
        cita.refresh_from_db()
        self.assertEqual(
            timezone.localtime(cita.inicio, tz).strftime("%H:%M"), "11:00"
        )

    def test_no_puede_mover_cita_de_otro_negocio(self):
        otro_emp = Empleado.objects.create(negocio=self.otro_negocio, nombre="X")
        otro_serv = Servicio.objects.create(
            negocio=self.otro_negocio, nombre="Corte", duracion_min=30, precio=50
        )
        otro_cli = Cliente.objects.create(
            negocio=self.otro_negocio, nombre="Ajena", telefono="5559999999"
        )
        tz = ZoneInfo(self.otro_negocio.zona_horaria)
        cita = Cita.objects.create(
            negocio=self.otro_negocio,
            cliente=otro_cli,
            empleado=otro_emp,
            servicio=otro_serv,
            inicio=datetime.combine(self.fecha, time(10, 0), tzinfo=tz),
            fin=datetime.combine(self.fecha, time(10, 30), tzinfo=tz),
            precio=50,
        )
        respuesta = self.client.get(reverse("agenda:cita_mover", args=[cita.pk]))
        self.assertEqual(respuesta.status_code, 404)