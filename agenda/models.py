from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

DIAS_SEMANA = [
    (0, "Lunes"),
    (1, "Martes"),
    (2, "Miércoles"),
    (3, "Jueves"),
    (4, "Viernes"),
    (5, "Sábado"),
    (6, "Domingo"),
]


class Negocio(models.Model):
    nombre = models.CharField(max_length=120)
    zona_horaria = models.CharField(max_length=64, default="America/Mexico_City")
    telefono_whatsapp = models.CharField(max_length=20, blank=True)
    whatsapp_activo = models.BooleanField(
        default=False, 
        help_text="Activa la API para que el bot de WhatsApp pueda consultar horarios y agendar."
    )
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre


class PerfilDueno(models.Model):
    """Liga a un usuario de Django con el negocio del que es dueño."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    negocio = models.ForeignKey(
        Negocio, on_delete=models.CASCADE, related_name="duenos"
    )

    def __str__(self):
        return f"{self.usuario} - {self.negocio}"


class Servicio(models.Model):
    negocio = models.ForeignKey(
        Negocio, on_delete=models.CASCADE, related_name="servicios"
    )
    nombre = models.CharField(max_length=120)
    duracion_min = models.PositiveSmallIntegerField(help_text="Duración en minutos")
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    activo = models.BooleanField(default=True)
    color = models.CharField(
        max_length=7,
        default="#4A90D9",
        help_text="Color hex para el calendario (ej. #4A90D9)",
    )

    def __str__(self):
        return f"{self.nombre} ({self.duracion_min} min)"


class Empleado(models.Model):
    negocio = models.ForeignKey(
        Negocio, on_delete=models.CASCADE, related_name="empleados"
    )
    nombre = models.CharField(max_length=120)
    activo = models.BooleanField(default=True)
    servicios = models.ManyToManyField(
        Servicio, blank=True, related_name="empleados"
    )

    def __str__(self):
        return self.nombre


class HorarioEmpleado(models.Model):
    """Una sola hora de entrada y de salida por día de la semana.
    Si un día no tiene registro, el empleado no trabaja ese día."""

    empleado = models.ForeignKey(
        Empleado, on_delete=models.CASCADE, related_name="horarios"
    )
    dia_semana = models.PositiveSmallIntegerField(choices=DIAS_SEMANA)
    hora_entrada = models.TimeField()
    hora_salida = models.TimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["empleado", "dia_semana"], name="horario_unico_por_dia"
            )
        ]
        ordering = ["empleado", "dia_semana"]

    def clean(self):
        if self.hora_entrada and self.hora_salida:
            if self.hora_salida <= self.hora_entrada:
                raise ValidationError("La hora de salida debe ser posterior a la de entrada.")

    def __str__(self):
        return f"{self.empleado} - {self.get_dia_semana_display()}"


class NoDisponiblePuntual(models.Model):
    """Periodo único en que el empleado no puede atender (emergencia, permiso)."""

    empleado = models.ForeignKey(
        Empleado, on_delete=models.CASCADE, related_name="no_disponible_puntual"
    )
    inicio = models.DateTimeField()
    fin = models.DateTimeField()
    motivo = models.CharField(max_length=200, blank=True)

    def clean(self):
        if self.inicio and self.fin and self.fin <= self.inicio:
            raise ValidationError("El fin debe ser posterior al inicio.")

    def __str__(self):
        return f"{self.empleado}: {self.inicio:%d/%m %H:%M} - {self.fin:%H:%M}"


class NoDisponibleRecurrente(models.Model):
    """Periodo que se repite cada semana (por ejemplo, la hora de comida)."""

    empleado = models.ForeignKey(
        Empleado, on_delete=models.CASCADE, related_name="no_disponible_recurrente"
    )
    dia_semana = models.PositiveSmallIntegerField(choices=DIAS_SEMANA)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    motivo = models.CharField(max_length=200, blank=True, default="Comida")

    def clean(self):
        if self.hora_inicio and self.hora_fin and self.hora_fin <= self.hora_inicio:
            raise ValidationError("La hora de fin debe ser posterior a la de inicio.")

    def __str__(self):
        return f"{self.empleado}: {self.get_dia_semana_display()} {self.hora_inicio:%H:%M}-{self.hora_fin:%H:%M}"


class Cliente(models.Model):
    negocio = models.ForeignKey(
        Negocio, on_delete=models.CASCADE, related_name="clientes"
    )
    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=20)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["negocio", "telefono"], name="cliente_unico_por_telefono"
            )
        ]

    def __str__(self):
        return f"{self.nombre} ({self.telefono})"


class Cita(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADA = "confirmada", "Confirmada"
        COMPLETADA = "completada", "Completada"
        CANCELADA = "cancelada", "Cancelada"
        NO_ASISTIO = "no_asistio", "No asistió"

    class Origen(models.TextChoices):
        MANUAL = "manual", "Manual"
        WHATSAPP = "whatsapp", "WhatsApp"

    negocio = models.ForeignKey(
        Negocio, on_delete=models.CASCADE, related_name="citas"
    )
    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name="citas"
    )
    empleado = models.ForeignKey(
        Empleado, on_delete=models.PROTECT, related_name="citas"
    )
    servicio = models.ForeignKey(
        Servicio, on_delete=models.PROTECT, related_name="citas"
    )
    inicio = models.DateTimeField()
    fin = models.DateTimeField()
    estado = models.CharField(
        max_length=12, choices=Estado.choices, default=Estado.PENDIENTE
    )
    origen = models.CharField(
        max_length=10, choices=Origen.choices, default=Origen.MANUAL
    )
    # El precio se copia del servicio al crear la cita, para que los cambios
    # futuros de precio no alteren el historial.
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    notas = models.TextField(blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["inicio"]
        indexes = [models.Index(fields=["empleado", "inicio"])]

    def clean(self):
        if self.inicio and self.fin and self.fin <= self.inicio:
            raise ValidationError("El fin debe ser posterior al inicio.")

    def __str__(self):
        return f"{self.cliente} - {self.servicio} - {self.inicio:%d/%m %H:%M}"