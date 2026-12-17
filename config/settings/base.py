"""Configuracion comun a todos los entornos del dashboard Beecker.

Las credenciales que en Apps Script vivian en PropertiesService se leen
de variables de entorno cargadas desde el archivo .env.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

"""BKD.001.001 - Configuracion del proyecto
Centraliza rutas, aplicaciones, cache y credenciales externas.
"""

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(
    dotenv_path=BASE_DIR / ".env",
    override=False,
)


def read_required_env(name: str) -> str:
    """
    Lee una variable de entorno obligatoria.

    Args:
        name: Nombre de la variable de entorno.

    Returns:
        El valor de la variable sin espacios alrededor.

    Raises:
        ImproperlyConfigured: Cuando la variable no existe o esta vacia.
    """
    value = os.getenv(name, "").strip()

    if not value:
        raise ImproperlyConfigured(
            f"La variable de entorno {name} debe estar configurada.",
        )

    return value


def read_int_env(name: str, default: int, *, allow_zero: bool = False) -> int:
    """
    Lee una variable de entorno entera y positiva.

    Args:
        name: Nombre de la variable de entorno.
        default: Valor usado cuando la variable no existe.
        allow_zero: Permite cero para desactivar una funcionalidad.

    Returns:
        El valor entero configurado.

    Raises:
        ImproperlyConfigured: Cuando el valor no es un entero positivo.
    """
    raw_value = os.getenv(name, str(default)).strip()

    try:
        value = int(raw_value)
    except ValueError as error:
        raise ImproperlyConfigured(
            f"La variable {name} debe ser un numero entero.",
        ) from error

    if value < 0 or (value == 0 and not allow_zero):
        requirement = "cero o mayor" if allow_zero else "mayor que cero"
        raise ImproperlyConfigured(
            f"La variable {name} debe ser {requirement}.",
        )

    return value


SECRET_KEY = read_required_env("DJANGO_SECRET_KEY")

DEBUG = False

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "DJANGO_ALLOWED_HOSTS",
        "127.0.0.1,localhost",
    ).split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "core.apps.CoreConfig",
    "apps.dashboard.apps.DashboardConfig",
    "apps.clockify.apps.ClockifyConfig",
    "apps.azure_devops.apps.AzureDevopsConfig",
    "apps.ejecutivo.apps.EjecutivoConfig",
    "apps.capacidad.apps.CapacidadConfig",
    "apps.gse.apps.GseConfig",
    "apps.minutas.apps.MinutasConfig",
    "apps.daily.apps.DailyConfig",
    "apps.aer.apps.AerConfig",
    "apps.recursos.apps.RecursosConfig",
    "apps.gmail.apps.GmailConfig",
    "apps.portal.apps.PortalConfig",
    "apps.datastore.apps.DatastoreConfig",
    "apps.profitability.apps.ProfitabilityConfig",
    "apps.access.apps.AccessConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.data_cache.SourceCacheMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.portal.services.capture_actor.CaptureActorMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.frontend.CspMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates", BASE_DIR / "frontend" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.frontend.frontend_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# PostgreSQL en UAT/PROD (DATABASE_URL, igual que Genesis); sin la
# variable se usa el SQLite local. Guarda sesiones, acuerdos ejecutivos y
# la base diaria de horas (apps.datastore).
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        ssl_require=os.getenv("DATABASE_SSL_REQUIRE", "").strip() == "1",
    ),
}

if DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    # SQLite local: las sincronizaciones programadas escriben mientras el
    # panel lee; WAL permite leer durante una escritura y la espera evita
    # «database is locked» por unos segundos.
    DATABASES["default"].setdefault("OPTIONS", {}).update(
        {"init_command": "PRAGMA journal_mode=WAL;", "timeout": 30}
    )

# Reemplaza a CacheService. Se usa cache en archivos para que los
# workers de gunicorn compartan el mismo contenido.
CACHES = {
    "default": {
        "BACKEND": "core.throttled_cache.ThrottledCullFileCache",
        "LOCATION": BASE_DIR / ".cache",
        "KEY_FUNCTION": "core.data_cache.make_key",
        "OPTIONS": {"MAX_ENTRIES": 10000, "CULL_FREQUENCY": 3},
    },
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation.MinimumLengthValidator"
        ),
    },
]

LANGUAGE_CODE = "es-mx"

# Misma zona horaria que appsscript.json.
TIME_ZONE = "America/Mexico_City"

USE_I18N = True

USE_TZ = True

STATIC_URL = "static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

# El frontend nuevo se publica en /static/app/ (CSS, JS e imagenes).
STATICFILES_DIRS = [("app", BASE_DIR / "frontend" / "static")]

# Raiz de la API que consume el JS. Si el portal se monta bajo otra ruta
# (por ejemplo dentro de Genesis), solo cambia este valor.
FRONTEND_API_BASE = "/api/v1/"

# Accesos (apps.access). Apagado, todas las personas pueden todo y ven todo,
# como antes. Encendido, se aplican las capacidades y el alcance del
# proveedor. Solo el valor 1 lo enciende; antes de encenderlo corre
# `manage.py access_setup --incluir-usuarios`.
ACCESS_ENFORCED = os.getenv("ACCESS_ENFORCED", "").strip() == "1"

# Deferred by the user until Genesis; keep normal EVA reads by default.
EVA_MONTHLY_CLOSES_ENABLED = os.getenv("EVA_MONTHLY_CLOSES_ENABLED", "0") == "1"
KPI_DM_AUTO_UPDATE_ENABLED = os.getenv("KPI_DM_AUTO_UPDATE_ENABLED", "0") == "1"
# Fuente de capacidades y alcance; Genesis entrara aqui como otro proveedor.
ACCESS_PROVIDER = "apps.access.providers.DjangoAccessProvider"

# Politica CSP (core/frontend.py). Obligatoria por defecto: el navegador
# rechaza scripts y estilos en linea. CSP_ENFORCE=0 la apaga de inmediato
# si una pantalla se rompiera en produccion; con CSP_REPORT_ONLY=1 solo
# anota en el log lo que rechazaria, sin bloquear.
CSP_ENFORCE = os.getenv("CSP_ENFORCE", "1") != "0"
CSP_REPORT_ONLY = os.getenv("CSP_REPORT_ONLY", "0") == "1"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

# El panel y la API exigen sesion iniciada fuera de desarrollo local,
# como el acceso DOMAIN de la Web App original.
PORTAL_LOGIN_REQUIRED = True

LOGIN_URL = "admin:login"

# Google Sheets: sustituye a SpreadsheetApp.getActiveSpreadsheet().
GOOGLE_SPREADSHEET_ID = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()

# Fuente de RH independiente del Panel Scrum y del catálogo operativo.
PLANILLA_MASTER_SPREADSHEET_ID = os.getenv(
    "PLANILLA_MASTER_SPREADSHEET_ID", ""
).strip()
PLANILLA_CAPACITY_FROM_MONTH = os.getenv(
    "PLANILLA_CAPACITY_FROM_MONTH", "2026-12"
).strip()

# Una ruta relativa se toma desde la carpeta del proyecto, para que
# funcione aunque el comando se ejecute desde otra carpeta (por ejemplo
# una tarea programada).
GOOGLE_CREDENTIALS_FILE = str(
    BASE_DIR / os.getenv("GOOGLE_CREDENTIALS_FILE", "key.json").strip(),
)

# Carpeta de Drive con las notas de Gemini (CARPETA_MINUTAS_ID). Debe
# compartirse con el correo de la cuenta de servicio.
GOOGLE_MINUTES_FOLDER_ID = os.getenv("GOOGLE_MINUTES_FOLDER_ID", "").strip()

TIME_ENTRY_SOURCE = os.getenv("TIME_ENTRY_SOURCE", "clockify").strip()

DASHBOARD_CACHE_TTL_SECONDS = read_int_env(
    "DASHBOARD_CACHE_TTL_SECONDS",
    360,
)

# Segundos que se reutiliza una hoja leida de Sheets entre peticiones.
# Las escrituras de la app la invalidan; los cambios manuales en el
# Spreadsheet se ven al vencer. 0 apaga la cache.
SHEETS_READ_CACHE_SECONDS = read_int_env(
    "SHEETS_READ_CACHE_SECONDS",
    900,
    allow_zero=True,
)

# 1: las hojas de entrada del portal (STORED_SHEETS) se leen de la base
# diaria, sin vencimiento, y se renuevan con sync_datastore.
SHEETS_STORE_ENABLED = os.getenv("SHEETS_STORE_ENABLED", "").strip() == "1"

# 1: Azure DevOps (work items, RAID, iteraciones y proyectos) se lee de la
# base diaria; un proyecto que no esta guardado se consulta en vivo.
AZURE_STORE_ENABLED = os.getenv("AZURE_STORE_ENABLED", "").strip() == "1"

# Credenciales de integraciones que se migran en fases siguientes.
CLOCKIFY_API_KEY = os.getenv("CLOCKIFY_API_KEY", "").strip()

CLOCKIFY_WORKSPACE_ID = os.getenv("CLOCKIFY_WORKSPACE_ID", "").strip()

# 1: las horas se leen de la base diaria (sync_datastore) en los meses
# ya sincronizados; los demas siguen consultando Clockify.
CLOCKIFY_STORE_ENABLED = os.getenv("CLOCKIFY_STORE_ENABLED", "").strip() == "1"

FINANCIAL_PREPARED_ENABLED = (
    os.getenv(
        "FINANCIAL_PREPARED_ENABLED",
        "1"
        if all(
            (CLOCKIFY_STORE_ENABLED, SHEETS_STORE_ENABLED, AZURE_STORE_ENABLED)
        )
        else "0",
    ).strip()
    == "1"
)

PROJECT_CAPTURES_DATABASE_ENABLED = (
    os.getenv("PROJECT_CAPTURES_DATABASE_ENABLED", "0").strip() == "1"
)

OPERATIONAL_PREPARED_ENABLED = (
    os.getenv(
        "OPERATIONAL_PREPARED_ENABLED",
        "1"
        if all(
            (CLOCKIFY_STORE_ENABLED, SHEETS_STORE_ENABLED, AZURE_STORE_ENABLED)
        )
        else "0",
    ).strip()
    == "1"
)

AZURE_DEVOPS_ORGANIZATION = os.getenv(
    "AZURE_DEVOPS_ORGANIZATION",
    "",
).strip()

AZURE_DEVOPS_PAT = os.getenv("AZURE_DEVOPS_PAT", "").strip()
# Team Project inicial del panel Daily (AZURE_DEVOPS_PROJECT del original);
# el selector del panel lo cambia sin tocar el .env.
AZURE_DEVOPS_PROJECT = os.getenv("AZURE_DEVOPS_PROJECT", "").strip()

# Inicio de sesion con Google para responder en los hilos de Gmail. El
# cliente se crea en Google Cloud (tipo "Aplicacion web") y la direccion
# http://127.0.0.1:8000/gmail/oauth/callback/ se registra como autorizada.
GOOGLE_OAUTH_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()

GOOGLE_OAUTH_CLIENT_SECRET = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()

# Solo si la direccion de regreso no se puede deducir de la peticion.
GOOGLE_OAUTH_REDIRECT_URI = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "").strip()

# Dominios de correo autorizados, separados por coma (vacio = cualquiera).
GOOGLE_OAUTH_ALLOWED_DOMAINS = [
    domain.strip().lower()
    for domain in os.getenv("GOOGLE_OAUTH_ALLOWED_DOMAINS", "").split(",")
    if domain.strip()
]

# draft: crea el borrador en el hilo para revisarlo en Gmail (por defecto).
# send: envia el correo directamente.
GMAIL_DELIVERY_MODE = os.getenv("GMAIL_DELIVERY_MODE", "draft").strip().lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
DASHBOARD_AI_BACKEND = (
    os.getenv("DASHBOARD_AI_BACKEND", "gemini").strip().lower()
)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}

# Corte opcional con zona horaria; limita reportes sin borrar las fuentes.
OPERATIONS_CAPACITY_CUTOFF = os.getenv("OPERATIONS_CAPACITY_CUTOFF", "")
