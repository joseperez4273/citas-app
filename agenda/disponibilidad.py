"""Lógica pura de disponibilidad.

No depende de Django ni de la base de datos: recibe datos simples y devuelve
los horarios de inicio en que se puede agendar un servicio. Más adelante, una
función aparte leerá la base de datos y llamará a ésta.
"""
from datetime import datetime, timedelta


def hay_traslape(inicio, fin, intervalos):
    """True si [inicio, fin) se traslapa con alguno de los intervalos.

    Tocarse en el borde (que un intervalo termine justo cuando otro empieza)
    NO cuenta como traslape.
    """
    for ocupado_ini, ocupado_fin in intervalos:
        if inicio < ocupado_fin and fin > ocupado_ini:
            return True
    return False


def horarios_libres(
    dia,
    tz,
    horario,
    duracion_min,
    ocupados=(),
    recurrentes=(),
    paso_min=15,
    ahora=None,
):
    """Devuelve la lista de datetimes (con zona horaria) donde cabe el servicio.

    dia:          date del día a consultar.
    tz:           tzinfo de la zona horaria del negocio.
    horario:      (hora_entrada, hora_salida) del empleado ese día, o None si
                  no trabaja.
    duracion_min: duración del servicio en minutos.
    ocupados:     lista de (inicio, fin) datetimes con zona horaria: citas
                  activas y periodos "no disponible" puntuales.
    recurrentes:  lista de (hora_inicio, hora_fin) del día de la semana
                  consultado (por ejemplo, la comida).
    paso_min:     cada cuántos minutos se ofrece un horario.
    ahora:        si se da, no se ofrecen horarios anteriores a este momento.
    """
    if duracion_min <= 0:
        raise ValueError("La duración debe ser mayor a cero.")
    if paso_min <= 0:
        raise ValueError("El paso debe ser mayor a cero.")
    if horario is None:
        return []

    hora_entrada, hora_salida = horario
    apertura = datetime.combine(dia, hora_entrada, tzinfo=tz)
    cierre = datetime.combine(dia, hora_salida, tzinfo=tz)

    bloqueados = list(ocupados)
    for rec_ini, rec_fin in recurrentes:
        bloqueados.append(
            (
                datetime.combine(dia, rec_ini, tzinfo=tz),
                datetime.combine(dia, rec_fin, tzinfo=tz),
            )
        )

    duracion = timedelta(minutes=duracion_min)
    paso = timedelta(minutes=paso_min)

    libres = []
    inicio = apertura
    while inicio + duracion <= cierre:
        fin = inicio + duracion
        if (ahora is None or inicio >= ahora) and not hay_traslape(
            inicio, fin, bloqueados
        ):
            libres.append(inicio)
        inicio += paso
    return libres