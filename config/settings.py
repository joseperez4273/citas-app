"""
Django settings for config project.
"""

from pathlib import Path
import os
import dj_database_url  # <-- IMPORTANTE: Nueva librería para la BD

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-l7&np**&0b$emk$2_txfc)@9lfx8*yx*bv4orm5p=2=nq9u#_u')

# SECURITY WARNING: don't run with debug turned on in production!
# Detecta automáticamente si estamos en Render. Si la variable existe, DEBUG=False
DEBUG = 'RENDER' not in os.environ

# Permitir el dominio de Render
ALLOWED_HOSTS = ['*']  # En producción estricta deberías poner tu dominio de Render aquí, pero '*' funciona por ahora
RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)


# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'agenda',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # <-- AÑADIDO: Servidor de estáticos
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# Usa PostgreSQL en Render, SQLite en local
DATABASES = {
    'default': dj_database_url.config(
        default=os.environ.get('DATABASE_URL', f'sqlite:///{BASE_DIR / "db.sqlite3"}'),
        conn_max_age=600
    )
}


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization
LANGUAGE_CODE = 'es-mx'
TIME_ZONE = 'America/Mexico_City'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'

# Le decimos a Django que busque los archivos estáticos en la carpeta "agenda/static"
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "agenda", "static"),
]

# Aquí es donde Render guardará los archivos en producción
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")

# Para que WhiteNoise comprima y sirva los archivos
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Email
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

# Acceso de usuarios
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "agenda:calendario"
LOGOUT_REDIRECT_URL = "login"

# --- CONFIGURACIÓN DE SEGURIDAD PARA PRODUCCIÓN (Play Store) ---
# Estas líneas protegen las cookies y la sesión. 
# Cuando subas a internet con HTTPS, las activaremos al 100%.
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'