import os
import django

# Configurar Django para que se ejecute de forma independiente
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from agenda.models import Negocio, PerfilDueno

try:
    # 1. Intentar crear el usuario si no existe
    user, created = User.objects.get_or_create(username='admin')
    if created:
        user.set_password('TuClaveSegura123')  # <--- CAMBIA ESTA CONTRASEÑA
        user.is_superuser = True
        user.is_staff = True
        user.save()
        print("¡Usuario admin creado con éxito!")
    else:
        print("El usuario admin ya existe.")

    # 2. Intentar crear el negocio y vincularlo
    negocio, neg_created = Negocio.objects.get_or_create(nombre='Barbería Principal')
    perfil, per_created = PerfilDueno.objects.get_or_create(usuario=user, defaults={'negocio': negocio})
    
    if per_created:
        print("¡Negocio vinculado al usuario!")
    else:
        print("El negocio ya estaba vinculado.")

except Exception as e:
    print(f"Error al crear el usuario: {e}")