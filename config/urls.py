from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from agenda import views as agenda_views
from agenda.views import registro

urlpatterns = [
    path("admin/", admin.site.urls),
    path("acceso/", auth_views.LoginView.as_view(), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    
    # Ruta para nuevos usuarios
    path("registro/", registro, name="registro"),
    
    # Archivos PWA
    path("manifest.json", agenda_views.serve_manifest, name="manifest"),
    path("sw.js", agenda_views.serve_sw, name="sw"),
    
    # Todo lo demás va a la app 'agenda'
    path("", include("agenda.urls")),
]