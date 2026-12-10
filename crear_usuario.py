import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from agenda.models import Negocio, PerfilDueno

def crear_admin():
    try:
        # 1. Buscamos al usuario o lo creamos si no existe
        user, created = User.objects.get_or_create(username='admin')
        
        # 2. FORZAMOS la contraseña SIEMPRE (por si ya existía con otra)
        user.set_password('Citas2026!')
        user.is_superuser = True
        user.is_staff = True
        user.is_active = True  # Aseguramos que no esté inactivo
        user.save()
        
        # 3. Aseguramos que tenga un negocio
        negocio, _ = Negocio.objects.get_or_create(nombre='Barbería Principal')
        PerfilDueno.objects.get_or_create(usuario=user, defaults={'negocio': negocio})
        
        return "Éxito: Contraseña de admin reseteada y negocio verificado."
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    print(crear_admin())