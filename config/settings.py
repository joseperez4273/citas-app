"""
Django settings for config project.
"""

from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
# En producción, esto debería venir de una variable de entorno (os.environ.get)
SECRET_KEY = 'django-insecure-l7&np**&0b$emk$2_txfc)@9lfx8*yx*bv4orm5p=2=nq9u#_u'

# SECURITY WARNING: don't run with debug turned on in production!
# Cambia a False cuando subas la app a Play Store / Producción
DEBUG = True

# Aquí pondrás tu dominio real, por ejemplo: ['citasbarber.com', 'www.citasbarber.com']
ALLOWED_HOSTS = ['*'] 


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
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
LANGUAGE_CODE = 'es-mx'
TIME_ZONE = 'America/Mexico_City'
USE_I18N = True
USE_TZ = True


STATIC_URL = 'static/'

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
LOGIN_REDIRECT_URL = "agenda:inicio"
LOGOUT_REDIRECT_URL = "login"

# --- CONFIGURACIÓN DE SEGURIDAD PARA PRODUCCIÓN (Play Store) ---
# Estas líneas protegen las cookies y la sesión. Cuando subas a internet con HTTPS, funcionarán automáticamente.
CSRF_COOKIE_SECURE = False  # Cambia a True cuando tengas HTTPS
SESSION_COOKIE_SECURE = False  # Cambia a True cuando tengas HTTPS
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'