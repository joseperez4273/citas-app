from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def dueno_requerido(vista):
    """Exige sesión iniciada y un usuario ligado a un negocio.

    Deja el negocio del usuario en `request.negocio`. Todas las pantallas deben
    usar este negocio para filtrar datos, de modo que cada dueño vea solo lo suyo.
    """

    @login_required
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        perfil = getattr(request.user, "perfil", None)
        if perfil is None:
            raise PermissionDenied("Este usuario no está ligado a ningún negocio.")
        request.negocio = perfil.negocio
        return vista(request, *args, **kwargs)

    return envoltura