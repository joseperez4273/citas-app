from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from django.test import TestCase

from .consultas import horarios_disponibles
from .models import (
    Cita,
    Cliente,
    Empleado,
    HorarioEmpleado,
    Negocio,
    NoDisponiblePuntual,
    NoDisponibleRecurrente,
    Servicio,
)

TZ = ZoneInfo("America/Mexico_City")
LUNES = date(2026, 12, 7)
MARTES = date(2026, 12, 8)
PASADO = datetime(2026, 1, 1, tzinfo=TZ)  # "ahora" lejano para que no filtre nada


def dt(hora, minuto=0, dia=LUNES):
    return datetime(dia.year, dia.month, dia.day, hora, minuto, tzinfo=TZ)


def horas(lista):
    return [d.strftime("%H:%M") for d in lista]


class HorariosDisponiblesTests(TestCase):
    def setUp(self):
        self.negocio = Negocio.objects.create(
            nombre="Barbería de prueba", zona_horaria="America/Mexico_City"
        )
        self.corte = Servicio.objects.create(
            negocio=self.negocio, nombre="Corte", duracion_min=30, precio=100
        )
        self.ana = Empleado.objects.create(negocio=self.negocio, nombre="Ana")
        self.ana.servicios.add(self.corte)
        HorarioEmpleado.objects.create(
            empleado=self.ana, dia_semana=0, hora_entrada=time(10), hora_salida=time(14)
        )
        self.cliente = Cliente.objects.create(
            negocio=self.negocio, nombre="Luis", telefono="3312345678"
        )

    def libres(self, empleado=None, servicio=None, dia=LUNES, ahora=PASADO):
        return horas(
            horarios_disponibles(
                empleado or self.ana, servicio or self.corte, dia, ahora=ahora
            )
        )

    def crear_cita(self, inicio, fin, estado=Cita.Estado.PENDIENTE, empleado=None):
        return Cita.objects.create(
            negocio=self.negocio,
            cliente=self.cliente,
            empleado=empleado or self.ana,
            servicio=self.corte,
            inicio=inicio,
            fin=fin,
            estado=estado,
            precio=100,
        )

    def test_dia_sin_horario(self):
        self.assertEqual(self.libres(dia=MARTES), [])

    def test_dia_libre(self):
        lista = self.libres()
        self.assertEqual(len(lista), 15)
        self.assertEqual(lista[0], "10:00")
        self.assertEqual(lista[-1], "13:30")

    def test_cita_pendiente_bloquea(self):
        self.crear_cita(dt(10, 30), dt(11))
        lista = self.libres()
        for bloqueado in ("10:15", "10:30", "10:45"):
            self.assertNotIn(bloqueado, lista)
        self.assertIn("10:00", lista)
        self.assertIn("11:00", lista)

    def test_cita_cancelada_libera_el_horario(self):
        self.crear_cita(dt(10, 30), dt(11), estado=Cita.Estado.CANCELADA)
        self.assertIn("10:30", self.libres())

    def test_cita_no_asistio_sigue_ocupando(self):
        self.crear_cita(dt(10, 30), dt(11), estado=Cita.Estado.NO_ASISTIO)
        self.assertNotIn("10:30", self.libres())

    def test_cita_de_otro_empleado_no_afecta(self):
        beto = Empleado.objects.create(negocio=self.negocio, nombre="Beto")
        beto.servicios.add(self.corte)
        HorarioEmpleado.objects.create(
            empleado=beto, dia_semana=0, hora_entrada=time(10), hora_salida=time(14)
        )
        self.crear_cita(dt(10), dt(10, 30), empleado=beto)
        self.assertIn("10:00", self.libres())
        self.assertNotIn("10:00", self.libres(empleado=beto))

    def test_comida_recurrente(self):
        NoDisponibleRecurrente.objects.create(
            empleado=self.ana, dia_semana=0, hora_inicio=time(12), hora_fin=time(13)
        )
        lista = self.libres()
        for bloqueado in ("11:45", "12:00", "12:15", "12:30", "12:45"):
            self.assertNotIn(bloqueado, lista)
        self.assertIn("11:30", lista)
        self.assertIn("13:00", lista)

    def test_recurrente_de_otro_dia_no_afecta(self):
        NoDisponibleRecurrente.objects.create(
            empleado=self.ana, dia_semana=1, hora_inicio=time(12), hora_fin=time(13)
        )
        self.assertIn("12:00", self.libres())

    def test_emergencia_puntual(self):
        NoDisponiblePuntual.objects.create(
            empleado=self.ana, inicio=dt(12), fin=dt(14), motivo="Emergencia"
        )
        lista = self.libres()
        self.assertEqual(lista[-1], "11:30")

    def test_empleado_que_no_hace_el_servicio(self):
        barba = Servicio.objects.create(
            negocio=self.negocio, nombre="Barba", duracion_min=20, precio=60
        )
        self.assertEqual(self.libres(servicio=barba), [])

    def test_empleado_inactivo(self):
        self.ana.activo = False
        self.ana.save()
        self.assertEqual(self.libres(), [])

    def test_servicio_inactivo(self):
        self.corte.activo = False
        self.corte.save()
        self.assertEqual(self.libres(), [])

    def test_no_ofrece_horarios_pasados(self):
        lista = self.libres(ahora=dt(11, 10))
        self.assertEqual(lista[0], "11:15")