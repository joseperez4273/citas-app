import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Negocio, Empleado, Servicio, Cliente, Cita
from . import consultas

def _parse_fecha(valor):
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None

@csrf_exempt
@require_GET
def api_horarios(request, negocio_id):
    """Devuelve los huecos disponibles para un empleado y servicio en una fecha."""
    try:
        negocio = Negocio.objects.get(pk=negocio_id, whatsapp_activo=True)
    except Negocio.DoesNotExist:
        return JsonResponse({"error": "Negocio no encontrado o bot inactivo."}, status=404)

    empleado_id = request.GET.get("empleado")
    servicio_id = request.GET.get("servicio")
    fecha_str = request.GET.get("fecha")

    fecha = _parse_fecha(fecha_str)
    if not fecha:
        return JsonResponse({"error": "Fecha inválida. Usa formato YYYY-MM-DD."}, status=400)

    try:
        empleado = Empleado.objects.get(pk=empleado_id, negocio=negocio)
        servicio = Servicio.objects.get(pk=servicio_id, negocio=negocio)
    except (Empleado.DoesNotExist, Servicio.DoesNotExist):
        return JsonResponse({"error": "Empleado o servicio no válido para este negocio."}, status=404)

    # Usamos la misma lógica de disponibilidad que la app web
    huecos = consultas.horarios_disponibles(empleado, servicio, fecha, ahora=None)
    
    # Formatear la respuesta para el bot
    resultados = [h.strftime("%H:%M") for h in huecos]

    return JsonResponse({
        "ok": True,
        "empleado": empleado.nombre,
        "servicio": servicio.nombre,
        "duracion_min": servicio.duracion_min,
        "fecha": fecha.isoformat(),
        "horarios_disponibles": resultados
    })

@csrf_exempt
@require_POST
def api_cita_nueva(request, negocio_id):
    """Crea una cita desde el bot de WhatsApp."""
    try:
        negocio = Negocio.objects.get(pk=negocio_id, whatsapp_activo=True)
    except Negocio.DoesNotExist:
        return JsonResponse({"error": "Negocio no encontrado o bot inactivo."}, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Cuerpo de la petición inválido (debe ser JSON)."}, status=400)

    empleado_id = data.get("empleado")
    servicio_id = data.get("servicio")
    fecha_str = data.get("fecha")
    hora_str = data.get("hora")
    cliente_nombre = data.get("cliente_nombre")
    cliente_telefono = data.get("cliente_telefono")

    if not all([empleado_id, servicio_id, fecha_str, hora_str, cliente_nombre, cliente_telefono]):
        return JsonResponse({"error": "Faltan datos obligatorios (empleado, servicio, fecha, hora, cliente_nombre, cliente_telefono)."}, status=400)

    fecha = _parse_fecha(fecha_str)
    if not fecha:
        return JsonResponse({"error": "Fecha inválida."}, status=400)

    try:
        empleado = Empleado.objects.get(pk=empleado_id, negocio=negocio)
        servicio = Servicio.objects.get(pk=servicio_id, negocio=negocio)
    except (Empleado.DoesNotExist, Servicio.DoesNotExist):
        return JsonResponse({"error": "Empleado o servicio no válido."}, status=404)

    tz = ZoneInfo(negocio.zona_horaria)
    try:
        hora = datetime.strptime(hora_str, "%H:%M").time()
        inicio_dt = datetime.combine(fecha, hora, tzinfo=tz)
    except ValueError:
        return JsonResponse({"error": "Hora inválida. Usa formato HH:MM."}, status=400)

    # Verificar disponibilidad en tiempo real
    disponibles = consultas.horarios_disponibles(empleado, servicio, fecha, ahora=None)
    if inicio_dt not in disponibles:
        return JsonResponse({"error": "Ese horario acaba de ser ocupado o ya no está disponible."}, status=409)

    # Obtener o crear el cliente
    cliente, _ = Cliente.objects.get_or_create(
        negocio=negocio,
        telefono=cliente_telefono,
        defaults={"nombre": cliente_nombre},
    )

    fin_dt = inicio_dt + timedelta(minutes=servicio.duracion_min)

    cita = Cita.objects.create(
        negocio=negocio,
        cliente=cliente,
        empleado=empleado,
        servicio=servicio,
        inicio=inicio_dt,
        fin=fin_dt,
        precio=servicio.precio,
        origen=Cita.Origen.WHATSAPP,
    )

    return JsonResponse({
        "ok": True,
        "mensaje": "Cita creada exitosamente.",
        "cita_id": cita.pk,
        "fecha": fecha.isoformat(),
        "hora": hora_str,
        "cliente": cliente.nombre,
        "empleado": empleado.nombre,
        "servicio": servicio.nombre
    })