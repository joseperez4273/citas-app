import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from agenda.models import Negocio, PerfilDueno

def crear_admin():
    try:
        user, created = User.objects.get_or_create(username='admin')
        if created:
            user.set_password('1234q1234')
            user.is_superuser = True
            user.is_staff = True
            user.save()
        
        negocio, _ = Negocio.objects.get_or_create(nombre='Barbería Principal')
        PerfilDueno.objects.get_or_create(usuario=user, defaults={'negocio': negocio})
        
        return "Éxito: Usuario 'admin' y negocio creados correctamente."
    except Exception as e:
        return f"Error: {e}"

# Esto permite ejecutarlo directamente desde la terminal
if __name__ == "__main__":
    print(crear_admin())