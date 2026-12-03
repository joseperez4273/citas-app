"""Consultas a la base de datos para calcular la disponibilidad."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

from .disponibilidad import horarios_libres
from .models import Cita, HorarioEmpleado, NoDisponiblePuntual, NoDisponibleRecurrente


def horarios_disponibles(empleado, servicio, dia, paso_min=15, ahora=None):
    """Horarios de inicio disponibles para un servicio con un empleado en un día.

    Reglas:
    - Si el empleado o el servicio están inactivos, no hay horarios.
    - Si el empleado no realiza ese servicio, no hay horarios.
    - Si el empleado no trabaja ese día de la semana, no hay horarios.
    - Las citas canceladas liberan el horario; las demás estados lo ocupan.
    - Se descuentan los periodos "no disponible" puntuales y recurrentes.
    - No se ofrecen horarios anteriores a `ahora` (por defecto, el momento actual).
    """
    if not empleado.activo or not servicio.activo:
        return []
    if not empleado.servicios.filter(pk=servicio.pk).exists():
        return []

    horario = HorarioEmpleado.objects.filter(
        empleado=empleado, dia_semana=dia.weekday()
    ).first()
    if horario is None:
        return []

    tz = ZoneInfo(empleado.negocio.zona_horaria)
    inicio_dia = datetime.combine(dia, time.min, tzinfo=tz)
    fin_dia = inicio_dia + timedelta(days=1)

    citas = Cita.objects.filter(
        empleado=empleado, inicio__lt=fin_dia, fin__gt=inicio_dia
    ).exclude(estado=Cita.Estado.CANCELADA)
    puntuales = NoDisponiblePuntual.objects.filter(
        empleado=empleado, inicio__lt=fin_dia, fin__gt=inicio_dia
    )

    ocupados = [(c.inicio, c.fin) for c in citas]
    ocupados += [(p.inicio, p.fin) for p in puntuales]

    recurrentes = list(
        NoDisponibleRecurrente.objects.filter(
            empleado=empleado, dia_semana=dia.weekday()
        ).values_list("hora_inicio", "hora_fin")
    )

    if ahora is None:
        ahora = timezone.now()

    return horarios_libres(
        dia,
        tz,
        (horario.hora_entrada, horario.hora_salida),
        servicio.duracion_min,
        ocupados=ocupados,
        recurrentes=recurrentes,
        paso_min=paso_min,
        ahora=ahora,
    )