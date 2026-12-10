from django.urls import path
from django.views.generic import RedirectView
from . import views
from . import views_api

app_name = "agenda"

urlpatterns = [
    # Redirección automática del Inicio al Calendario
    path("", RedirectView.as_view(pattern_name="agenda:calendario", permanent=False), name="inicio"),
    
    path("calendario/", views.calendario, name="calendario"),
    path("configuracion/", views.configuracion, name="configuracion"),
    
    # Servicios
    path("servicios/", views.servicios_lista, name="servicios"),
    path("servicios/nuevo/", views.servicio_nuevo, name="servicio_nuevo"),
    path("servicios/<int:pk>/editar/", views.servicio_editar, name="servicio_editar"),
    path("servicios/<int:pk>/alternar/", views.servicio_alternar, name="servicio_alternar"),
    
    # Empleados
    path("empleados/", views.empleados_lista, name="empleados"),
    path("empleados/nuevo/", views.empleado_nuevo, name="empleado_nuevo"),
    path("empleados/<int:pk>/editar/", views.empleado_editar, name="empleado_editar"),
    path("empleados/<int:pk>/alternar/", views.empleado_alternar, name="empleado_alternar"),
    path("empleados/<int:pk>/horario/", views.empleado_horario, name="empleado_horario"),
    path("empleados/<int:pk>/no-disponible/", views.empleado_no_disponible, name="empleado_no_disponible"),
    path("empleados/<int:pk>/no-disponible/puntual/nuevo/", views.no_disponible_puntual_nuevo, name="no_disponible_puntual_nuevo"),
    path("empleados/<int:pk>/no-disponible/recurrente/nuevo/", views.no_disponible_recurrente_nuevo, name="no_disponible_recurrente_nuevo"),
    
    # Citas (Web)
    path("cita/nueva/", views.cita_nueva, name="cita_nueva"),
    path("cita/<int:pk>/mover/", views.cita_mover, name="cita_mover"),
    path("cita/<int:pk>/estado/", views.cita_cambiar_estado, name="cita_cambiar_estado"),
    
    # PWA (Manifest y Service Worker)
    path("manifest.json", views.serve_manifest, name="manifest"),
    path("sw.js", views.serve_sw, name="sw"),

    # API para el Bot de WhatsApp
    path("api/<int:negocio_id>/horarios/", views_api.api_horarios, name="api_horarios"),
    path("api/<int:negocio_id>/citas/", views_api.api_cita_nueva, name="api_cita_nueva"),
]