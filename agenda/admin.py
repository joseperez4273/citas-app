from django.contrib import admin

from . import models


@admin.register(models.Cita)
class CitaAdmin(admin.ModelAdmin):
    list_display = ("inicio", "cliente", "empleado", "servicio", "estado", "origen")
    list_filter = ("estado", "empleado")


for modelo in (
    models.Negocio,
    models.PerfilDueno,
    models.Servicio,
    models.Empleado,
    models.HorarioEmpleado,
    models.NoDisponiblePuntual,
    models.NoDisponibleRecurrente,
    models.Cliente,
):
    admin.site.register(modelo)