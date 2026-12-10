from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.http import HttpResponse
from agenda import views as agenda_views
from crear_usuario import crear_admin

def iniciar_app(request):
    resultado = crear_admin()
    return HttpResponse(f"<h1>Iniciando App</h1><p>{resultado}</p><br><a href='/acceso/'>Ir al Login</a>")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("acceso/", auth_views.LoginView.as_view(), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    
    # Ruta para crear el usuario administrador
    path("iniciar/", iniciar_app),
    
    # Rutas PWA
    path("manifest.json", agenda_views.serve_manifest, name="manifest"),
    path("sw.js", agenda_views.serve_sw, name="sw"),
    
    path("", include("agenda.urls")),
]