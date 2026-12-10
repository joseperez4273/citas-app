from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from agenda import views as agenda_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("acceso/", auth_views.LoginView.as_view(), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    
    # Rutas PWA explícitas para que PWABuilder y Bubblewrap las encuentren
    path("manifest.json", agenda_views.serve_manifest, name="manifest"),
    path("sw.js", agenda_views.serve_sw, name="sw"),
    
    path("", include("agenda.urls")),
]