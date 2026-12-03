from datetime import date, datetime, time, timedelta, timezone
from unittest import TestCase

from .disponibilidad import hay_traslape, horarios_libres

TZ = timezone(timedelta(hours=-6))
DIA = date(2026, 12, 7)


def dt(hora, minuto=0):
    return datetime(2026, 12, 7, hora, minuto, tzinfo=TZ)


def horas(lista):
    """Convierte la lista de datetimes a texto 'HH:MM' para comparar fácil."""
    return [d.strftime("%H:%M") for d in lista]


class HayTraslapeTests(TestCase):
    def test_traslape_parcial(self):
        self.assertTrue(hay_traslape(dt(10), dt(11), [(dt(10, 30), dt(11, 30))]))

    def test_tocarse_en_el_borde_no_cuenta(self):
        self.assertFalse(hay_traslape(dt(10), dt(11), [(dt(11), dt(12))]))
        self.assertFalse(hay_traslape(dt(11), dt(12), [(dt(10), dt(11))]))

    def test_sin_intervalos(self):
        self.assertFalse(hay_traslape(dt(10), dt(11), []))


class HorariosLibresTests(TestCase):
    def test_empleado_que_no_trabaja_ese_dia(self):
        self.assertEqual(horarios_libres(DIA, TZ, None, 30), [])

    def test_dia_completamente_libre(self):
        res = horarios_libres(DIA, TZ, (time(10), time(12)), 30)
        self.assertEqual(
            horas(res),
            ["10:00", "10:15", "10:30", "10:45", "11:00", "11:15", "11:30"],
        )

    def test_servicio_mas_largo_que_la_jornada(self):
        self.assertEqual(horarios_libres(DIA, TZ, (time(10), time(11)), 90), [])

    def test_duracion_que_no_encaja_en_la_cuadricula(self):
        # 40 min con paso de 15: el último inicio posible es 11:15 (termina 11:55).
        res = horarios_libres(DIA, TZ, (time(10), time(12)), 40)
        self.assertEqual(horas(res)[-1], "11:15")

    def test_una_cita_bloquea_solo_lo_que_se_traslapa(self):
        ocupados = [(dt(10, 30), dt(11))]
        res = horarios_libres(DIA, TZ, (time(10), time(12)), 30, ocupados=ocupados)
        self.assertEqual(horas(res), ["10:00", "11:00", "11:15", "11:30"])

    def test_comida_recurrente(self):
        res = horarios_libres(
            DIA,
            TZ,
            (time(10), time(13)),
            30,
            recurrentes=[(time(11), time(11, 30))],
        )
        lista = horas(res)
        self.assertIn("10:30", lista)  # termina 11:00, justo cuando empieza la comida
        self.assertIn("11:30", lista)  # empieza justo cuando termina la comida
        for bloqueado in ("10:45", "11:00", "11:15"):
            self.assertNotIn(bloqueado, lista)

    def test_emergencia_desde_las_3_hasta_el_cierre(self):
        res = horarios_libres(
            DIA,
            TZ,
            (time(10), time(20)),
            60,
            paso_min=30,
            ocupados=[(dt(15), dt(20))],
        )
        lista = horas(res)
        self.assertEqual(lista[-1], "14:00")
        self.assertNotIn("14:30", lista)

    def test_no_ofrece_horarios_pasados(self):
        res = horarios_libres(
            DIA, TZ, (time(10), time(12)), 30, ahora=dt(11, 10)
        )
        self.assertEqual(horas(res), ["11:15", "11:30"])

    def test_un_ocupado_de_otro_dia_no_afecta(self):
        ayer = datetime(2026, 12, 6, 10, 0, tzinfo=TZ)
        res = horarios_libres(
            DIA,
            TZ,
            (time(10), time(11)),
            30,
            ocupados=[(ayer, ayer + timedelta(hours=1))],
        )
        self.assertEqual(horas(res), ["10:00", "10:15", "10:30"])

    def test_los_resultados_llevan_zona_horaria(self):
        res = horarios_libres(DIA, TZ, (time(10), time(11)), 30)
        self.assertTrue(all(d.tzinfo is not None for d in res))

    def test_duracion_invalida(self):
        with self.assertRaises(ValueError):
            horarios_libres(DIA, TZ, (time(10), time(11)), 0)

    def test_paso_invalido(self):
        with self.assertRaises(ValueError):
            horarios_libres(DIA, TZ, (time(10), time(11)), 30, paso_min=0)