import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import (
    DIAS_SEMANA,
    Cita,
    Cliente,
    Empleado,
    HorarioEmpleado,
    NoDisponiblePuntual,
    NoDisponibleRecurrente,
    Servicio,
    Negocio,
)


class ServicioForm(forms.ModelForm):
    class Meta:
        model = Servicio
        fields = ["nombre", "duracion_min", "precio", "color"]
        labels = {
            "nombre": "Nombre del servicio",
            "duracion_min": "Duración (minutos)",
            "precio": "Precio",
            "color": "Color en el calendario",
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
            "duracion_min": forms.NumberInput(
                attrs={"min": 1, "max": 600, "inputmode": "numeric"}
            ),
            "precio": forms.NumberInput(
                attrs={"min": 0, "step": "0.01", "inputmode": "decimal"}
            ),
            "color": forms.TextInput(
                attrs={
                    "type": "color",
                    "style": "width: 80px; height: 48px; padding: 4px;",
                }
            ),
        }

    def __init__(self, *args, negocio, **kwargs):
        super().__init__(*args, **kwargs)
        self.negocio = negocio

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        repetidos = Servicio.objects.filter(negocio=self.negocio, nombre__iexact=nombre)
        if self.instance.pk:
            repetidos = repetidos.exclude(pk=self.instance.pk)
        if repetidos.exists():
            raise forms.ValidationError("Ya tienes un servicio con ese nombre.")
        return nombre

    def clean_duracion_min(self):
        duracion = self.cleaned_data["duracion_min"]
        if duracion < 1 or duracion > 600:
            raise forms.ValidationError("La duración debe estar entre 1 y 600 minutos.")
        return duracion

    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        if precio < 0:
            raise forms.ValidationError("El precio no puede ser negativo.")
        return precio

    def clean_color(self):
        color = self.cleaned_data["color"].strip()
        if not color.startswith("#") or len(color) != 7:
            raise forms.ValidationError(
                "El color debe ser un hexadecimal como #4A90D9."
            )
        return color.upper()


class EmpleadoForm(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = ["nombre", "activo", "servicios"]
        labels = {
            "nombre": "Nombre del empleado",
            "activo": "Activo",
            "servicios": "Servicios que realiza",
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
            "servicios": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, negocio, **kwargs):
        super().__init__(*args, **kwargs)
        self.negocio = negocio
        self.fields["servicios"].queryset = Servicio.objects.filter(
            negocio=negocio, activo=True
        ).order_by("nombre")

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        repetidos = Empleado.objects.filter(negocio=self.negocio, nombre__iexact=nombre)
        if self.instance.pk:
            repetidos = repetidos.exclude(pk=self.instance.pk)
        if repetidos.exists():
            raise forms.ValidationError("Ya tienes un empleado con ese nombre.")
        return nombre


class HorarioDiaForm(forms.Form):
    """Un solo día dentro de la pantalla de horario semanal."""

    trabaja = forms.BooleanField(required=False, label="Trabaja")
    hora_entrada = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"type": "time"}),
        label="Entrada",
    )
    hora_salida = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"type": "time"}),
        label="Salida",
    )

    def clean(self):
        datos = super().clean()
        if not datos.get("trabaja"):
            return datos
        entrada = datos.get("hora_entrada")
        salida = datos.get("hora_salida")
        if not entrada or not salida:
            raise forms.ValidationError("Si marca que trabaja, indica entrada y salida.")
        if salida <= entrada:
            raise forms.ValidationError("La salida debe ser posterior a la entrada.")
        return datos


class NoDisponiblePuntualForm(forms.ModelForm):
    class Meta:
        model = NoDisponiblePuntual
        fields = ["inicio", "fin", "motivo"]
        labels = {
            "inicio": "Desde",
            "fin": "Hasta",
            "motivo": "Motivo (opcional)",
        }
        widgets = {
            "inicio": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "fin": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "motivo": forms.TextInput(attrs={"autocomplete": "off"}),
        }

    def __init__(self, *args, empleado, **kwargs):
        super().__init__(*args, **kwargs)
        self.empleado = empleado
        self.fields["inicio"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["fin"].input_formats = ["%Y-%m-%dT%H:%M"]
        if self.instance.pk:
            self.initial["inicio"] = self.instance.inicio.strftime("%Y-%m-%dT%H:%M")
            self.initial["fin"] = self.instance.fin.strftime("%Y-%m-%dT%H:%M")

    def clean(self):
        datos = super().clean()
        inicio = datos.get("inicio")
        fin = datos.get("fin")
        if inicio and fin and fin <= inicio:
            raise forms.ValidationError("El fin debe ser posterior al inicio.")
        return datos

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.empleado = self.empleado
        if commit:
            obj.save()
        return obj


class NoDisponibleRecurrenteForm(forms.ModelForm):
    class Meta:
        model = NoDisponibleRecurrente
        fields = ["dia_semana", "hora_inicio", "hora_fin", "motivo"]
        labels = {
            "dia_semana": "Día",
            "hora_inicio": "Desde",
            "hora_fin": "Hasta",
            "motivo": "Motivo",
        }
        widgets = {
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fin": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, empleado, **kwargs):
        super().__init__(*args, **kwargs)
        self.empleado = empleado
        self.fields["hora_inicio"].input_formats = ["%H:%M", "%H:%M:%S"]
        self.fields["hora_fin"].input_formats = ["%H:%M", "%H:%M:%S"]

    def clean(self):
        datos = super().clean()
        inicio = datos.get("hora_inicio")
        fin = datos.get("hora_fin")
        if inicio and fin and fin <= inicio:
            raise forms.ValidationError("La hora de fin debe ser posterior a la de inicio.")
        return datos

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.empleado = self.empleado
        if commit:
            obj.save()
        return obj


class CitaForm(forms.Form):
    """Formulario de alta de cita: cliente por nombre+teléfono y notas."""

    cliente_nombre = forms.CharField(
        max_length=120,
        label="Nombre del cliente",
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    cliente_telefono = forms.CharField(
        max_length=20,
        label="Teléfono",
        widget=forms.TextInput(attrs={"autocomplete": "off", "inputmode": "tel"}),
    )
    notas = forms.CharField(
        required=False,
        label="Notas (opcional)",
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, negocio, **kwargs):
        super().__init__(*args, **kwargs)
        self.negocio = negocio

    def clean_cliente_telefono(self):
        telefono = self.cleaned_data["cliente_telefono"].strip()
        if not telefono:
            raise forms.ValidationError("El teléfono es obligatorio.")
        return telefono

    def clean_cliente_nombre(self):
        return self.cleaned_data["cliente_nombre"].strip()

    def obtener_cliente(self):
        """Devuelve el cliente existente del negocio o lo crea si no existe."""
        telefono = self.cleaned_data["cliente_telefono"]
        nombre = self.cleaned_data["cliente_nombre"]
        cliente, _ = Cliente.objects.get_or_create(
            negocio=self.negocio,
            telefono=telefono,
            defaults={"nombre": nombre},
        )
        return cliente


class NegocioForm(forms.ModelForm):
    class Meta:
        model = Negocio
        fields = ["nombre", "zona_horaria", "telefono_whatsapp", "whatsapp_activo"]
        labels = {
            "nombre": "Nombre del negocio",
            "zona_horaria": "Zona horaria",
            "telefono_whatsapp": "Teléfono de WhatsApp",
            "whatsapp_activo": "Activar bot de WhatsApp",
        }
        help_texts = {
            "whatsapp_activo": "Si está activo, el bot podrá consultar horarios y agendar citas. Si lo desactivas, la app seguirá funcionando de forma manual.",
        }


# --- VALIDADOR DE CONTRASEÑA SEGURA ---
def validar_password_segura(value):
    if not re.search(r'[A-Z]', value):
        raise ValidationError("La contraseña debe contener al menos una letra mayúscula.")
    if not re.search(r'[a-z]', value):
        raise ValidationError("La contraseña debe contener al menos una letra minúscula.")
    if not re.search(r'[0-9]', value):
        raise ValidationError("La contraseña debe contener al menos un número.")
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
        raise ValidationError("La contraseña debe contener al menos un símbolo (ej. !, @, #, $, %).")


class RegistroForm(UserCreationForm):
    nombre_negocio = forms.CharField(
        max_length=120, 
        label="Nombre de tu negocio",
        widget=forms.TextInput(attrs={"placeholder": "Ej. Barbería, Clínica, Taller..."})
    )
    email = forms.EmailField(required=True, label="Correo electrónico")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "nombre_negocio")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Añadimos nuestro validador personalizado a la contraseña
        self.fields['password1'].validators.append(validar_password_segura)
        
        # Actualizamos los textos de ayuda
        self.fields['username'].help_text = "Obligatorio. 150 caracteres o menos. Solo letras, números y @/./+/-/_."
        self.fields['password1'].help_text = (
            "Debe tener al menos 8 caracteres.<br>"
            "Debe incluir al menos una <strong>mayúscula</strong>, una <strong>minúscula</strong>, un <strong>número</strong> y un <strong>símbolo</strong> (!, @, #, $, %).<br>"
            "No puede ser una contraseña común ni completamente numérica."
        )
        self.fields['password2'].help_text = "Ingresa la misma contraseña para verificar."