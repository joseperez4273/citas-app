from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
import os
from django.conf import settings
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import consultas
from .decoradores import dueno_requerido
from .forms import (
    CitaForm,
    EmpleadoForm,
    HorarioDiaForm,
    NoDisponiblePuntualForm,
    NoDisponibleRecurrenteForm,
    ServicioForm,
    NegocioForm,
    RegistroForm,
)
from .models import (
    DIAS_SEMANA,
    Cita,
    Empleado,
    HorarioEmpleado,
    Servicio,
    Negocio,
    PerfilDueno,
)

# ---------- Registro de nuevos negocios ----------

def registro(request):
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            # 1. Crear el usuario
            user = form.save()
            
            # 2. Crear el negocio
            negocio = Negocio.objects.create(nombre=form.cleaned_data["nombre_negocio"])
            
            # 3. Crear el perfil del dueño
            PerfilDueno.objects.create(usuario=user, negocio=negocio)
            
            # 4. Iniciar sesión automáticamente
            login(request, user)
            messages.success(request, "¡Cuenta creada! Bienvenido a tu nuevo negocio.")
            return redirect("agenda:calendario")
    else:
        form = RegistroForm()
    
    return render(request, "registration/registro.html", {"form": form})

@dueno_requerido
def inicio(request):
    return redirect("agenda:calendario")

# ---------- Configuración ----------

@dueno_requerido
def configuracion(request):
    negocio = request.negocio
    if request.method == "POST":
        form = NegocioForm(request.POST, instance=negocio)
        if form.is_valid():
            form.save()
            messages.success(request, "Configuración guardada.")
            return redirect("agenda:configuracion")
    else:
        form = NegocioForm(instance=negocio)
    return render(request, "agenda/configuracion.html", {"negocio": negocio, "form": form})

# ---------- Servicios ----------

@dueno_requerido
def servicios_lista(request):
    servicios = Servicio.objects.filter(negocio=request.negocio).order_by("-activo", "nombre")
    return render(request, "agenda/servicios_lista.html", {"negocio": request.negocio, "servicios": servicios})

def _formulario_servicio(request, servicio, titulo):
    if request.method == "POST":
        form = ServicioForm(request.POST, instance=servicio, negocio=request.negocio)
        if form.is_valid():
            guardado = form.save(commit=False)
            guardado.negocio = request.negocio
            guardado.save()
            messages.success(request, "Servicio guardado.")
            return redirect("agenda:servicios")
    else:
        form = ServicioForm(instance=servicio, negocio=request.negocio)
    return render(request, "agenda/servicio_form.html", {"negocio": request.negocio, "form": form, "titulo": titulo})

@dueno_requerido
def servicio_nuevo(request):
    return _formulario_servicio(request, None, "Nuevo servicio")

@dueno_requerido
def servicio_editar(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, negocio=request.negocio)
    return _formulario_servicio(request, servicio, "Editar servicio")

@require_POST
@dueno_requerido
def servicio_alternar(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, negocio=request.negocio)
    servicio.activo = not servicio.activo
    servicio.save(update_fields=["activo"])
    messages.success(request, "Servicio activado." if servicio.activo else "Servicio desactivado.")
    return redirect("agenda:servicios")

# ---------- Empleados ----------

@dueno_requerido
def empleados_lista(request):
    empleados = Empleado.objects.filter(negocio=request.negocio).order_by("-activo", "nombre")
    return render(request, "agenda/empleados_lista.html", {"negocio": request.negocio, "empleados": empleados})

def _formulario_empleado(request, empleado, titulo):
    if request.method == "POST":
        form = EmpleadoForm(request.POST, instance=empleado, negocio=request.negocio)
        if form.is_valid():
            guardado = form.save(commit=False)
            guardado.negocio = request.negocio
            guardado.save()
            form.save_m2m()
            messages.success(request, "Empleado guardado.")
            return redirect("agenda:empleados")
    else:
        form = EmpleadoForm(instance=empleado, negocio=request.negocio)
    return render(request, "agenda/empleado_form.html", {"negocio": request.negocio, "form": form, "titulo": titulo})

@dueno_requerido
def empleado_nuevo(request):
    return _formulario_empleado(request, None, "Nuevo empleado")

@dueno_requerido
def empleado_editar(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    return _formulario_empleado(request, empleado, "Editar empleado")

@require_POST
@dueno_requerido
def empleado_alternar(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    empleado.activo = not empleado.activo
    empleado.save(update_fields=["activo"])
    messages.success(request, "Empleado activado." if empleado.activo else "Empleado desactivado.")
    return redirect("agenda:empleados")

# ---------- Horario semanal ----------

@dueno_requerido
def empleado_horario(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    existentes = {h.dia_semana: h for h in HorarioEmpleado.objects.filter(empleado=empleado)}

    if request.method == "POST":
        formularios = []
        valido = True
        for dia, nombre in DIAS_SEMANA:
            prefijo = f"dia_{dia}"
            form = HorarioDiaForm(request.POST, prefix=prefijo)
            formularios.append((dia, nombre, form))
            if not form.is_valid():
                valido = False
        if valido:
            for dia, nombre, form in formularios:
                if form.cleaned_data["trabaja"]:
                    HorarioEmpleado.objects.update_or_create(
                        empleado=empleado,
                        dia_semana=dia,
                        defaults={
                            "hora_entrada": form.cleaned_data["hora_entrada"],
                            "hora_salida": form.cleaned_data["hora_salida"],
                        },
                    )
                else:
                    HorarioEmpleado.objects.filter(empleado=empleado, dia_semana=dia).delete()
            messages.success(request, "Horario guardado.")
            return redirect("agenda:empleados")
    else:
        formularios = []
        for dia, nombre in DIAS_SEMANA:
            existente = existentes.get(dia)
            datos = {
                "trabaja": bool(existente),
                "hora_entrada": existente.hora_entrada if existente else None,
                "hora_salida": existente.hora_salida if existente else None,
            }
            formularios.append((dia, nombre, HorarioDiaForm(initial=datos, prefix=f"dia_{dia}")))
    return render(request, "agenda/empleado_horario.html", {"negocio": request.negocio, "empleado": empleado, "formularios": formularios})

# ---------- No disponible ----------

@dueno_requerido
def empleado_no_disponible(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    puntuales = empleado.no_disponible_puntual.order_by("inicio")
    recurrentes = empleado.no_disponible_recurrente.order_by("dia_semana", "hora_inicio")
    return render(request, "agenda/no_disponible_lista.html", {"negocio": request.negocio, "empleado": empleado, "puntuales": puntuales, "recurrentes": recurrentes})

@dueno_requerido
def no_disponible_puntual_nuevo(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    if request.method == "POST":
        form = NoDisponiblePuntualForm(request.POST, empleado=empleado)
        if form.is_valid():
            form.save()
            messages.success(request, "Periodo no disponible guardado.")
            return redirect("agenda:empleado_no_disponible", pk=empleado.pk)
    else:
        form = NoDisponiblePuntualForm(empleado=empleado)
    return render(request, "agenda/no_disponible_form.html", {"negocio": request.negocio, "empleado": empleado, "form": form, "titulo": "Nuevo periodo no disponible"})

@dueno_requerido
def no_disponible_recurrente_nuevo(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk, negocio=request.negocio)
    if request.method == "POST":
        form = NoDisponibleRecurrenteForm(request.POST, empleado=empleado)
        if form.is_valid():
            form.save()
            messages.success(request, "Periodo recurrente guardado.")
            return redirect("agenda:empleado_no_disponible", pk=empleado.pk)
    else:
        form = NoDisponibleRecurrenteForm(empleado=empleado)
    return render(request, "agenda/no_disponible_form.html", {"negocio": request.negocio, "empleado": empleado, "form": form, "titulo": "Nuevo periodo recurrente"})

# ---------- Calendario y Citas ----------

def _parse_fecha(valor):
    if valor:
        try:
            return datetime.strptime(valor, "%Y-%m-%d").date()
        except ValueError:
            pass
    return timezone.localdate()

@dueno_requerido
def calendario(request):
    negocio = request.negocio
    fecha = _parse_fecha(request.GET.get("fecha"))
    tz = ZoneInfo(negocio.zona_horaria)

    todos_empleados = Empleado.objects.filter(negocio=negocio, activo=True).order_by("nombre")
    seleccionados_ids = request.GET.getlist("empleados")
    if seleccionados_ids:
        empleados = todos_empleados.filter(pk__in=seleccionados_ids)
    else:
        empleados = todos_empleados

    if not empleados.exists():
        return render(request, "agenda/calendario.html", {"negocio": negocio, "fecha": fecha, "todos_empleados": todos_empleados, "mensaje": "No hay empleados seleccionados."})

    dia_semana = fecha.weekday()
    horarios_del_dia = HorarioEmpleado.objects.filter(empleado__in=empleados, dia_semana=dia_semana)
    
    if not horarios_del_dia.exists():
        return render(request, "agenda/calendario.html", {"negocio": negocio, "fecha": fecha, "todos_empleados": todos_empleados, "mensaje": "Ninguno de los empleados seleccionados trabaja este día."})

    entrada_min = min(h.hora_entrada for h in horarios_del_dia)
    salida_max = max(h.hora_salida for h in horarios_del_dia)

    rango_horas = []
    hora_actual = datetime.combine(fecha, entrada_min, tzinfo=tz)
    hora_fin = datetime.combine(fecha, salida_max, tzinfo=tz)
    while hora_actual < hora_fin:
        rango_horas.append(hora_actual)
        hora_actual += timedelta(hours=1)

    inicio_dia = datetime.combine(fecha, time.min, tzinfo=tz)
    fin_dia = inicio_dia + timedelta(days=1)
    
    citas = Cita.objects.filter(negocio=negocio, empleado__in=empleados, inicio__lt=fin_dia, fin__gt=inicio_dia).exclude(estado=Cita.Estado.CANCELADA).select_related("cliente", "servicio")

    citas_por_empleado = {e.pk: [] for e in empleados}
    for c in citas:
        citas_por_empleado[c.empleado_id].append(c)

    columnas_calendario = []
    for e in empleados:
        columnas_calendario.append({
            "empleado": e,
            "citas": citas_por_empleado.get(e.pk, [])
        })

    return render(request, "agenda/calendario.html", {
        "negocio": negocio,
        "fecha": fecha,
        "fecha_anterior": fecha - timedelta(days=1),
        "fecha_siguiente": fecha + timedelta(days=1),
        "empleados": empleados,
        "todos_empleados": todos_empleados,
        "rango_horas": rango_horas,
        "columnas_calendario": columnas_calendario,
    })

@dueno_requerido
def cita_nueva(request):
    negocio = request.negocio
    empleados = Empleado.objects.filter(negocio=negocio, activo=True).order_by("nombre")
    servicios = Servicio.objects.filter(negocio=negocio, activo=True).order_by("nombre")
    fecha = _parse_fecha(request.POST.get("fecha") or request.GET.get("fecha"))
    inicio_txt = request.POST.get("inicio") or request.GET.get("inicio") or ""
    
    empleado = None
    if empleados:
        emp_id = request.POST.get("empleado") or request.GET.get("empleado")
        empleado = (empleados.filter(pk=emp_id).first() if emp_id else None) or empleados.first()
    servicio = None
    if servicios:
        serv_id = request.POST.get("servicio") or request.GET.get("servicio")
        servicio = (servicios.filter(pk=serv_id).first() if serv_id else None) or servicios.first()

    if not empleado or not servicio:
        messages.error(request, "Necesitas un empleado y un servicio activos.")
        return redirect("agenda:calendario")

    tz = ZoneInfo(negocio.zona_horaria)
    inicio_dt = None
    if inicio_txt:
        try:
            hora = datetime.strptime(inicio_txt, "%H:%M").time()
            inicio_dt = datetime.combine(fecha, hora, tzinfo=tz)
        except ValueError:
            pass

    if request.method == "POST":
        form = CitaForm(request.POST, negocio=negocio)
        if form.is_valid():
            if inicio_dt is None:
                form.add_error(None, "Falta la hora de inicio.")
            else:
                disponibles = consultas.horarios_disponibles(empleado, servicio, fecha, ahora=None)
                if inicio_dt not in disponibles:
                    form.add_error(None, "Esa hora no está disponible. Actualiza el calendario y elige otro hueco.")
                else:
                    cliente = form.obtener_cliente()
                    fin_dt = inicio_dt + timedelta(minutes=servicio.duracion_min)
                    Cita.objects.create(
                        negocio=negocio,
                        cliente=cliente,
                        empleado=empleado,
                        servicio=servicio,
                        inicio=inicio_dt,
                        fin=fin_dt,
                        precio=servicio.precio,
                        notas=form.cleaned_data.get("notas", ""),
                        origen=Cita.Origen.MANUAL,
                    )
                    messages.success(request, "Cita creada.")
                    return redirect(f"{redirect('agenda:calendario').url}?fecha={fecha.isoformat()}&empleados={empleado.pk}")
    else:
        form = CitaForm(negocio=negocio)

    return render(request, "agenda/cita_form.html", {"negocio": negocio, "form": form, "empleado": empleado, "servicio": servicio, "fecha": fecha, "inicio_txt": inicio_txt})

@dueno_requerido
def cita_mover(request, pk):
    negocio = request.negocio
    cita = get_object_or_404(Cita, pk=pk, negocio=negocio)
    empleado = cita.empleado
    servicio = cita.servicio
    tz = ZoneInfo(negocio.zona_horaria)
    fecha_original = timezone.localtime(cita.inicio, tz).date()
    fecha = _parse_fecha(request.GET.get("fecha") or request.POST.get("fecha") or fecha_original.isoformat())

    huecos = consultas.horarios_disponibles(empleado, servicio, fecha, ahora=None)
    if timezone.localtime(cita.inicio, tz).date() == fecha:
        huecos = [h for h in huecos if h != cita.inicio]

    if request.method == "POST":
        inicio_txt = request.POST.get("inicio", "")
        nuevo_inicio = None
        try:
            hora = datetime.strptime(inicio_txt, "%H:%M").time()
            nuevo_inicio = datetime.combine(fecha, hora, tzinfo=tz)
        except ValueError:
            messages.error(request, "Hora inválida.")
        
        if nuevo_inicio:
            if nuevo_inicio not in huecos:
                messages.error(request, "Esa hora no está disponible.")
            else:
                cita.inicio = nuevo_inicio
                cita.fin = nuevo_inicio + timedelta(minutes=servicio.duracion_min)
                cita.save(update_fields=["inicio", "fin"])
                messages.success(request, "Cita movida.")
                return redirect(f"{redirect('agenda:calendario').url}?fecha={fecha.isoformat()}&empleados={empleado.pk}")

    return render(request, "agenda/cita_mover.html", {"negocio": negocio, "cita": cita, "empleado": empleado, "servicio": servicio, "fecha": fecha, "huecos": huecos})

@require_POST
@dueno_requerido
def cita_cambiar_estado(request, pk):
    cita = get_object_or_404(Cita, pk=pk, negocio=request.negocio)
    nuevo = request.POST.get("estado")
    validos = {e[0] for e in Cita.Estado.choices}
    if nuevo not in validos:
        messages.error(request, "Estado inválido.")
    else:
        cita.estado = nuevo
        cita.save(update_fields=["estado"])
        messages.success(request, f"Cita marcada como {cita.get_estado_display().lower()}.")
    fecha = timezone.localtime(cita.inicio, ZoneInfo(request.negocio.zona_horaria)).date()
    return redirect(f"{redirect('agenda:calendario').url}?fecha={fecha.isoformat()}&empleados={cita.empleado_id}")

# ---------- PWA ----------

def serve_manifest(request):
    file_path = os.path.join(settings.BASE_DIR, 'agenda', 'static', 'agenda', 'manifest.json')
    with open(file_path, 'r') as f:
        return HttpResponse(f.read(), content_type='application/manifest+json')

def serve_sw(request):
    file_path = os.path.join(settings.BASE_DIR, 'agenda', 'static', 'agenda', 'sw.js')
    with open(file_path, 'r') as f:
        return HttpResponse(f.read(), content_type='application/javascript')