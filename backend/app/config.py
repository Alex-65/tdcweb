"""
Flask application configuration.
Loads settings from environment variables. Secrets and the database
password have no default: they come from the environment (backend/.env in
development, /etc/tdcweb/backend.env in production) or are None.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file
load_dotenv()

# The committed sample env file; any value in it is public and must never
# be accepted as a production secret.
ENV_EXAMPLE_PATH = Path(__file__).resolve().parent.parent / '.env.example'

# Case-insensitive substrings that mark a value as a placeholder.
_PLACEHOLDER_MARKERS = ('change', 'placeholder', 'example', 'dev-', 'insecure')

_MIN_SECRET_LENGTH = 32


class ConfigurationError(RuntimeError):
    """The configuration is unsafe to boot with. Messages never carry values."""


def _env_example_values():
    """Return the set of non-empty values assigned in ENV_EXAMPLE_PATH."""
    try:
        text = ENV_EXAMPLE_PATH.read_text(encoding='utf-8')
    except FileNotFoundError:
        return set()
    values = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        value = line.split('=', 1)[1].strip().strip('"').strip("'")
        if value:
            values.add(value)
    return values


class Config:
    """Base configuration class."""

    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    FLASK_PORT = int(os.environ.get('FLASK_PORT', 9502))

    # Database
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    DB_NAME = os.environ.get('DB_NAME', 'tdcweb')
    DB_USER = os.environ.get('DB_USER', 'tdcweb')
    DB_PASSWORD = os.environ.get('DB_PASSWORD')
    DB_POOL_SIZE = int(os.environ.get('DB_POOL_SIZE', 10))

    # Redis
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

    # Email
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'localhost')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@thedreamerscave.club')

    # OAuth - Google
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET')

    # OAuth - Discord
    DISCORD_CLIENT_ID = os.environ.get('DISCORD_CLIENT_ID')
    DISCORD_CLIENT_SECRET = os.environ.get('DISCORD_CLIENT_SECRET')

    # OAuth - Facebook
    FACEBOOK_CLIENT_ID = os.environ.get('FACEBOOK_CLIENT_ID')
    FACEBOOK_CLIENT_SECRET = os.environ.get('FACEBOOK_CLIENT_SECRET')

    # Google Calendar
    GOOGLE_CALENDAR_CREDENTIALS_PATH = os.environ.get('GOOGLE_CALENDAR_CREDENTIALS_PATH')
    GOOGLE_CALENDAR_INTERNAL_ID = os.environ.get('GOOGLE_CALENDAR_INTERNAL_ID')
    GOOGLE_CALENDAR_PUBLIC_ID = os.environ.get('GOOGLE_CALENDAR_PUBLIC_ID')

    # Facebook Integration
    FACEBOOK_PAGE_ACCESS_TOKEN = os.environ.get('FACEBOOK_PAGE_ACCESS_TOKEN')
    FACEBOOK_PAGE_ID = os.environ.get('FACEBOOK_PAGE_ID')
    FACEBOOK_GROUP_ID = os.environ.get('FACEBOOK_GROUP_ID')

    # Patreon
    PATREON_CLIENT_ID = os.environ.get('PATREON_CLIENT_ID')
    PATREON_CLIENT_SECRET = os.environ.get('PATREON_CLIENT_SECRET')
    PATREON_CREATOR_ACCESS_TOKEN = os.environ.get('PATREON_CREATOR_ACCESS_TOKEN')
    PATREON_WEBHOOK_SECRET = os.environ.get('PATREON_WEBHOOK_SECRET')

    # File Storage
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', '/data1/tdcweb/uploads')
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # 16MB

    # Application
    DEFAULT_LANGUAGE = os.environ.get('DEFAULT_LANGUAGE', 'en')
    SUPPORTED_LANGUAGES = os.environ.get('SUPPORTED_LANGUAGES', 'en,it,fr,es').split(',')
    BASE_URL = os.environ.get('BASE_URL', 'http://localhost:5000')

    # App version
    APP_VERSION = '0.1.0'

    # CORS: browser origins allowed to call /api/* cross-origin. Production
    # serves the site and the API from the same origin through Apache, so
    # only the public site origins are listed; credentials are never
    # allowed cross-origin.
    CORS_ORIGINS = ('https://thedreamerscave.club', 'https://www.thedreamerscave.club')


class DevelopmentConfig(Config):
    """Development configuration."""

    DEBUG = True
    TESTING = False
    CORS_ORIGINS = Config.CORS_ORIGINS + (
        'http://localhost:3000',
        'http://localhost:5173',
        'http://localhost:9503',
    )


class ProductionConfig(Config):
    """Production configuration.

    Hard requirement: SECRET_KEY and JWT_SECRET_KEY come from the
    environment and are strong. create_app() calls validate() for this
    class before anything else boots, so a production boot with a missing,
    short or placeholder-shaped secret fails loudly instead of signing
    admin JWTs with a guessable key.
    """

    DEBUG = False
    TESTING = False

    @classmethod
    def validate(cls):
        """Refuse missing, short (< 32 chars) or placeholder-shaped secrets.

        A value is placeholder-shaped when it contains a placeholder marker
        (case-insensitive) or equals any value in backend/.env.example.
        Raises ConfigurationError naming the key; never the value.
        """
        example_values = _env_example_values()
        for key in ('SECRET_KEY', 'JWT_SECRET_KEY'):
            value = getattr(cls, key, None)
            if not value:
                raise ConfigurationError(f'{key} is not set')
            if len(value) < _MIN_SECRET_LENGTH:
                raise ConfigurationError(
                    f'{key} is shorter than {_MIN_SECRET_LENGTH} characters'
                )
            lowered = value.lower()
            if value in example_values or any(m in lowered for m in _PLACEHOLDER_MARKERS):
                raise ConfigurationError(f'{key} looks like a placeholder value')


class TestingConfig(Config):
    """Testing configuration."""

    DEBUG = True
    TESTING = True
    DB_NAME = os.environ.get('DB_NAME_TEST', 'tdcweb_test')


# Configuration mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': ProductionConfig
}


def get_config():
    """Get configuration based on FLASK_ENV environment variable.

    An unset or unknown FLASK_ENV selects ProductionConfig: the safe
    default is the one that validates its secrets. Development and tests
    must say so explicitly (dev.sh and tests/conftest.py do).
    """
    env = os.environ.get('FLASK_ENV', 'production')
    return config.get(env, config['default'])
