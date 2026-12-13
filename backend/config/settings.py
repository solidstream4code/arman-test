"""
Django settings for Arman Wellness Enterprise store management system.
"""
import os
from pathlib import Path

from .env import secret

BASE_DIR = Path(__file__).resolve().parent.parent


# --- Lightweight .env loader (no extra dependency) -------------------------
def _load_dotenv(path):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def _env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


_load_dotenv(BASE_DIR / ".env")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = secret(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-this-in-production-arman-wellness-2026",
)

# SECURITY WARNING: don't run with debug turned on in production!
# Defaults to True for local dev; set DJANGO_DEBUG=false in production (Koyeb).
DEBUG = _env_bool("DJANGO_DEBUG", True)

# Comma-separated list, e.g. "myapp.koyeb.app,api.example.com". "*" by default.
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    # Local
    "store",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
# In production set DATABASE_URL (Postgres) — it overrides SQLite above.
_database_url = secret("DATABASE_URL")
if _database_url:
    import dj_database_url

    # ssl_require off by default → psycopg uses sslmode=prefer, which works for
    # both a self-hosted Postgres (no SSL) and managed providers (SSL). Set
    # DB_SSL_REQUIRE=true to force SSL (e.g. some managed databases).
    DATABASES["default"] = dj_database_url.parse(
        _database_url, conn_max_age=600, ssl_require=_env_bool("DB_SSL_REQUIRE", False)
    )
elif os.environ.get("POSTGRES_HOST"):
    # Kubernetes: host/user/db from env vars (ConfigMap), password from a mounted
    # Secret file via POSTGRES_PASSWORD_FILE. Separate fields also mean special
    # characters in the password can't break a URL.
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "NAME": os.environ.get("POSTGRES_DB", "arman"),
        "USER": os.environ.get("POSTGRES_USER", "arman"),
        "PASSWORD": secret("POSTGRES_PASSWORD"),
        "CONN_MAX_AGE": 600,
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Lagos"
USE_I18N = True
USE_TZ = True

# --- Static files (served by WhiteNoise in production) ---
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- Media (product images & payment proofs) ---
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

_static_backend = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
    if not DEBUG
    else "django.contrib.staticfiles.storage.StaticFilesStorage"
)
_default_backend = "django.core.files.storage.FileSystemStorage"

# Store uploaded media on S3-compatible storage (e.g. Cloudflare R2) when
# USE_S3=true. Required in production because Koyeb's filesystem is ephemeral
# (uploaded files would be lost on every redeploy/restart).
USE_S3 = _env_bool("USE_S3", False)
if USE_S3:
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY = secret("AWS_SECRET_ACCESS_KEY", "")
    AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "")
    AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL", "") or None
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "auto")
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN", "") or None
    AWS_QUERYSTRING_AUTH = _env_bool("AWS_QUERYSTRING_AUTH", False)
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
    _default_backend = "storages.backends.s3.S3Storage"

STORAGES = {
    "default": {"BACKEND": _default_backend},
    "staticfiles": {"BACKEND": _static_backend},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "store.pagination.DefaultPagination",
    "PAGE_SIZE": 50,
}

# CORS — allow the Vite dev server locally, plus the production frontend(s)
# passed via CORS_ALLOWED_ORIGINS env (comma-separated Netlify URLs).
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
_extra_cors = os.environ.get("CORS_ALLOWED_ORIGINS", "")
if _extra_cors:
    CORS_ALLOWED_ORIGINS += [o.strip() for o in _extra_cors.split(",") if o.strip()]
CORS_ALLOW_CREDENTIALS = True

# CSRF trusted origins — needed for Django admin login over HTTPS in production.
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()
]

# Koyeb/Netlify terminate TLS in front of the app.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Production security hardening (only when DEBUG is off).
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = _env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = _env_bool("SECURE_HSTS_PRELOAD", True)

# Upload limit for payment proofs: 25 MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 26214400  # 25 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 26214400  # 25 MB

# ---------------------------------------------------------------------------
# Store-specific configuration (single store). Edit here to rebrand.
# ---------------------------------------------------------------------------
STORE_CONFIG = {
    "name": "Arman Wellness Enterprise",
    "tagline": "Nurturing health. Perfecting Skin",
    "phone": "+2348140232635",
    "email": "nafisatabdulhakeem0808@gmail.com",
    "address": "Gidan Mango Junction, along Bida road, Minna, Niger State",
    "currency": "₦",
    "pickup_address": "Gidan Mango Junction, along Bida road, Minna, Niger State",
    "pickup_instruction": "Call the number (+2348140232635) before coming.",
    "delivery_note": "Delivery attracts an extra price that will be covered by the customer. "
    "We will contact you after your order to arrange the delivery fee.",
    "receipt_footer": "Thank you for shopping with us",
    "admin_whatsapp": "+2348140232635",
    "bank_accounts": [
        {
            "bank_name": "Moniepoint",
            "account_name": "Arman Wellness Enterprise",
            "account_number": "6986514194",
        },
        {
            "bank_name": "United Bank of Africa",
            "account_name": "Arman Wellness Enterprise",
            "account_number": "1029810074",
        },
    ],
    "payment_instructions": "Pay to any of the accounts below and upload your payment proof to complete your order.",
}

# ---------------------------------------------------------------------------
# WhatsApp Cloud API (Meta) — automatic vendor notification on new orders.
# Configure via backend/.env (see backend/.env.example). Stays disabled until
# WHATSAPP_ENABLED=true and credentials are provided, so the app runs fine
# without it. See README for how to create the message template.
# ---------------------------------------------------------------------------
WHATSAPP = {
    "ENABLED": _env_bool("WHATSAPP_ENABLED", False),
    "API_VERSION": os.environ.get("WHATSAPP_API_VERSION", "v21.0"),
    "PHONE_NUMBER_ID": os.environ.get("WHATSAPP_PHONE_NUMBER_ID", ""),
    "ACCESS_TOKEN": secret("WHATSAPP_ACCESS_TOKEN", ""),
    # Vendor number that RECEIVES notifications (international digits, no '+').
    "RECIPIENT": os.environ.get("WHATSAPP_RECIPIENT", "2348140232635"),
    # Template mode (recommended) works any time; text mode only delivers
    # inside a 24h customer-service window (useful for quick testing).
    "USE_TEMPLATE": _env_bool("WHATSAPP_USE_TEMPLATE", True),
    "TEMPLATE_NAME": os.environ.get("WHATSAPP_TEMPLATE_NAME", "order_notification"),
    "TEMPLATE_LANG": os.environ.get("WHATSAPP_TEMPLATE_LANG", "en_US"),
}

# ---------------------------------------------------------------------------
# Telegram order notifications (free, instant, no templates). Enable with
# TELEGRAM_ENABLED=true + a bot token from @BotFather + the recipient chat id.
# ---------------------------------------------------------------------------
TELEGRAM = {
    "ENABLED": _env_bool("TELEGRAM_ENABLED", False),
    "BOT_TOKEN": secret("TELEGRAM_BOT_TOKEN", ""),
    "CHAT_ID": os.environ.get("TELEGRAM_CHAT_ID", ""),
}
