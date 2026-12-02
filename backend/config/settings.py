"""
Cấu hình Django cho dự án Airbnb Clone (HTTT21).

Các giá trị nhạy cảm / phụ thuộc môi trường được đọc từ file .env
(xem .env.example). Mặc định dùng SQL Server; đặt DB_ENGINE=sqlite để
chạy nhanh khi chưa cài SQL Server.
"""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    return str(env(key, default)).lower() in ("1", "true", "yes", "on")


SECRET_KEY = env("SECRET_KEY", "dev-insecure-secret-key-change-me")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "*").split(",")]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Thư viện bên thứ ba
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    # Ứng dụng của dự án
    "apps.common",
    "apps.accounts",
    "apps.rooms",
    "apps.bookings",
    "apps.payments",
    "apps.reviews",
    "apps.reports",
    "apps.notifications",
    "apps.assistant",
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

# ---------------------------------------------------------------------------
# Cơ sở dữ liệu: SQL Server (mặc định) hoặc SQLite
# ---------------------------------------------------------------------------
DB_ENGINE = env("DB_ENGINE", "mssql").lower()

if DB_ENGINE in ("postgres", "postgresql"):
    # Bản deploy trực tuyến (Render): PostgreSQL miễn phí, chuỗi kết nối trong DATABASE_URL
    import dj_database_url
    DATABASES = {"default": dj_database_url.parse(env("DATABASE_URL"), conn_max_age=600)}
elif DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "mssql",
            "NAME": env("DB_NAME", "AirbnbCloneDB"),
            "USER": env("DB_USER", "sa"),
            "PASSWORD": env("DB_PASSWORD", ""),
            "HOST": env("DB_HOST", "localhost"),
            "PORT": env("DB_PORT", "1433"),
            "OPTIONS": {
                "driver": env("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
                # Cho phép chứng chỉ tự ký của SQL Server cài trên máy cá nhân
                "extra_params": env(
                    "DB_EXTRA_PARAMS", "TrustServerCertificate=yes;Encrypt=no"
                ),
            },
        }
    }
    # Dùng driver thuần Python (không cần cài ODBC Driver): DB_PYTHON_DRIVER=mssql_python
    if env("DB_PYTHON_DRIVER"):
        DATABASES["default"]["OPTIONS"]["python_driver"] = env("DB_PYTHON_DRIVER")

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["apps.accounts.backends.EmailRoleBackend"]
# email không còn UNIQUE toàn bảng (chỉ UNIQUE theo email + vai trò) -> tắt cảnh báo USERNAME_FIELD
SILENCED_SYSTEM_CHECKS = ["auth.E003", "auth.W004"]

# Chuỗi migration gốc của token_blacklist có bước ALTER cột token_id đang có
# ràng buộc UNIQUE -> SQL Server báo lỗi 5074. Dùng một migration gộp, tạo
# thẳng lược đồ cuối cùng (tương thích cả SQL Server lẫn SQLite).
MIGRATION_MODULES = {"token_blacklist": "apps.common.jwt_migrations"}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 6}},
]

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)   # tránh cảnh báo của WhiteNoise khi chưa chạy collectstatic
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Django REST Framework + JWT
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.StandardPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.common.exceptions.custom_exception_handler",
    "DEFAULT_THROTTLE_RATES": {"assistant": env("ASSISTANT_RATE", "30/min"), "availability": "60/min"},
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(env("JWT_ACCESS_MINUTES", 60))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(env("JWT_REFRESH_DAYS", 7))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Airbnb Clone API (HTTT21)",
    "DESCRIPTION": "RESTful API hệ thống quản lý lưu trú & căn hộ dịch vụ",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "UserRoleEnum": "apps.accounts.models.User.Role",
        "RoomStatusEnum": "apps.rooms.models.Room.Status",
        "BookingStatusEnum": "apps.bookings.models.Booking.Status",
    },
}

# ---------------------------------------------------------------------------
# CORS – cho phép frontend React gọi API
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = [
    o.strip() for o in env("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
]
# VD trên Render: CORS_ALLOWED_ORIGIN_REGEXES=^https://.*\.onrender\.com$
CORS_ALLOWED_ORIGIN_REGEXES = [r for r in env("CORS_ALLOWED_ORIGIN_REGEXES", "").split(",") if r]
CSRF_TRUSTED_ORIGINS = [o for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o]

# Chạy sau proxy HTTPS (Render) → URL ảnh trả về dạng https://
if env_bool("BEHIND_PROXY", bool(env("RENDER"))):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SERVE_MEDIA = env_bool("SERVE_MEDIA", True)
# Bản deploy 1 dịch vụ: Django phục vụ luôn giao diện React đã build (thư mục frontend_dist)
FRONTEND_DIST = BASE_DIR / "frontend_dist"
if FRONTEND_DIST.exists():
    WHITENOISE_ROOT = FRONTEND_DIST
# Nơi lưu ảnh tải lên: "db" = lưu trong CSDL (bắt buộc trên Render miễn phí vì ổ đĩa bị xóa mỗi lần
# máy chủ ngủ / khởi động lại / deploy), "file" = thư mục media/ (máy cá nhân).
MEDIA_STORAGE = env("MEDIA_STORAGE", "db" if env("RENDER") else "file").lower()
STORAGES = {
    "default": {"BACKEND": "apps.common.storage.DatabaseStorage" if MEDIA_STORAGE == "db"
                else "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# ---------------------------------------------------------------------------
# Nghiệp vụ
# ---------------------------------------------------------------------------
FRONTEND_URL = env("FRONTEND_URL", env("RENDER_EXTERNAL_URL", "http://localhost:5173"))
SERVICE_FEE_RATE = float(env("SERVICE_FEE_RATE", 0.05))  # phí dịch vụ 5%
MAX_ROOM_IMAGES = int(env("MAX_ROOM_IMAGES", 20))
MAX_IMAGE_SIZE_MB = int(env("MAX_IMAGE_SIZE_MB", 5))

# ---------------------------------------------------------------------------
# Email (quên mật khẩu). Gmail: EMAIL_HOST=smtp.gmail.com, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD = mật khẩu ứng dụng
# Chưa cấu hình -> chế độ demo: API trả mã OTP để thử luồng (tắt bằng PASSWORD_RESET_DEMO=False)
# ---------------------------------------------------------------------------
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", 587))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 15
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "StayHub <no-reply@stayhub.local>")
EMAIL_ENABLED = bool(EMAIL_HOST and EMAIL_HOST_USER)
EMAIL_BACKEND = ("django.core.mail.backends.smtp.EmailBackend" if EMAIL_ENABLED
                 else "django.core.mail.backends.console.EmailBackend")
PASSWORD_RESET_DEMO = env_bool("PASSWORD_RESET_DEMO", True)

# Trợ lý AI: luôn chạy được theo luật; thêm khóa Google Gemini (aistudio.google.com) để trả lời tự nhiên hơn
GEMINI_API_KEY = env("GEMINI_API_KEY", "")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-2.5-flash")

# Phương thức thanh toán hệ thống cho phép chủ nhà chọn (công tắc chung, mặc định mở cả 3).
# VD chỉ cho chuyển khoản: ENABLED_PAYMENT_METHODS=bank
ENABLED_PAYMENT_METHODS = [m.strip() for m in env("ENABLED_PAYMENT_METHODS", "vnpay,bank,cash").split(",") if m.strip()]

# ---------------------------------------------------------------------------
# VNPay sandbox – đăng ký tại https://sandbox.vnpayment.vn/devreg/
# ---------------------------------------------------------------------------
VNPAY = {
    "TMN_CODE": env("VNPAY_TMN_CODE", ""),
    "HASH_SECRET": env("VNPAY_HASH_SECRET", ""),
    "PAYMENT_URL": env(
        "VNPAY_PAYMENT_URL", "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
    ),
    "RETURN_URL": env("VNPAY_RETURN_URL", f"{FRONTEND_URL.rstrip('/')}/payment/vnpay-return"),
    "VERSION": "2.1.0",
}
