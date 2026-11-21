"""
Smoke test for Phase 4B.1 backend foundation + Phase 4 holistic-review guard.

Verifies:
  - Password hash + verify round-trip and salting
  - JWT access-token round-trip
  - JWT type-claim is enforced
  - User model create + fetch with fixture cleanup
  - Role hierarchy (admin >= staff >= user)
  - A production boot refuses missing, short (< 32 chars) or
    placeholder-shaped SECRET_KEY / JWT_SECRET_KEY, and accepts strong
    random ones
  - FLASK_ENV unset (or unknown) selects ProductionConfig
  - No secret or DB password literal fallback remains in the config

If all pass, the foundation is ready and prod cannot boot with public or
weak secrets.
"""
from __future__ import annotations

import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest

import app.config as _config
from app import create_app
from app.config import ConfigurationError, ProductionConfig, get_config
from app.models.user import User
from app.utils.jwt_helpers import issue_access_token, issue_refresh_token, verify_token
from app.utils.password import hash_password, verify_password


def test_password_hash_verify_roundtrip(app):
    """Hash + verify works; bcrypt produces fresh salt each call."""
    h = hash_password("foo")
    assert verify_password("foo", h)
    assert not verify_password("bar", h)

    # Sanity: bcrypt salts are random, so two hashes of the same input differ.
    h2 = hash_password("foo")
    assert h != h2
    assert verify_password("foo", h2)


def test_jwt_access_token_roundtrip(app):
    """issue + verify yields the original claims."""
    with app.app_context():
        token = issue_access_token(user_id=1, role="user")
        payload = verify_token(token, "access")

    assert payload is not None
    assert payload["sub"] == 1
    assert payload["role"] == "user"
    assert payload["type"] == "access"
    assert "iat" in payload and "exp" in payload


def test_jwt_refresh_token_distinguished_from_access(app):
    """Verifying an access token as a refresh token must fail (None)."""
    with app.app_context():
        access = issue_access_token(user_id=1, role="user")
        refresh = issue_refresh_token(user_id=1)

        # Cross-type verification: each must reject the other.
        assert verify_token(access, "refresh") is None
        assert verify_token(refresh, "access") is None

        # Sanity: same-type verification still passes.
        assert verify_token(access, "access") is not None
        assert verify_token(refresh, "refresh") is not None


def test_user_model_create_and_fetch(fresh_user, app):
    """Fixture user is reachable via get_by_id / get_by_email / get_by_username."""
    with app.app_context():
        assert fresh_user.id is not None

        by_id = User.get_by_id(fresh_user.id)
        assert by_id is not None
        assert by_id.email == fresh_user.email
        assert by_id.username == fresh_user.username
        assert by_id.role == "user"

        by_email = User.get_by_email(fresh_user.email)
        assert by_email is not None and by_email.id == fresh_user.id

        by_username = User.get_by_username(fresh_user.username)
        assert by_username is not None and by_username.id == fresh_user.id

        # to_dict() default must NOT leak the hash.
        d = fresh_user.to_dict()
        assert "password_hash" not in d
        d_sensitive = fresh_user.to_dict(include_sensitive=True)
        assert "password_hash" in d_sensitive


def test_user_role_hierarchy(admin_user, staff_user, fresh_user):
    """admin >= staff >= user; reverse is False; unknown role is False."""
    # admin satisfies everything below it.
    assert admin_user.has_role("admin")
    assert admin_user.has_role("staff")
    assert admin_user.has_role("user")

    # staff satisfies staff + user but NOT admin.
    assert staff_user.has_role("staff")
    assert staff_user.has_role("user")
    assert not staff_user.has_role("admin")

    # user only satisfies user.
    assert fresh_user.has_role("user")
    assert not fresh_user.has_role("staff")
    assert not fresh_user.has_role("admin")

    # Unknown role -> False (no crash).
    assert not admin_user.has_role("superadmin")


# ------------------------------------------------- production secret validation
#
# create_app(ProductionConfig) calls ProductionConfig.validate() before
# anything else boots. The tests set the class attributes directly (the
# values the environment would have provided) and replace init_pool with a
# no-op so an accepted boot never touches a database.

_SECRET_KEYS = ("SECRET_KEY", "JWT_SECRET_KEY")


def _strong_secret() -> str:
    return secrets.token_urlsafe(48)  # 64 URL-safe characters


@pytest.fixture
def prod_secrets(monkeypatch):
    """Give ProductionConfig strong secrets and a no-op pool; return a setter."""
    monkeypatch.setattr("app.init_pool", lambda app: None)
    for key in _SECRET_KEYS:
        monkeypatch.setattr(ProductionConfig, key, _strong_secret())

    def _set(key: str, value):
        monkeypatch.setattr(ProductionConfig, key, value)

    return _set


def test_production_boot_accepts_strong_random_secrets(prod_secrets):
    app = create_app(ProductionConfig)
    assert app.config["DEBUG"] is False


@pytest.mark.parametrize("key", _SECRET_KEYS)
@pytest.mark.parametrize("value", [None, ""])
def test_production_boot_refuses_missing_secret(prod_secrets, key, value):
    prod_secrets(key, value)
    with pytest.raises(ConfigurationError, match=f"{key} is not set"):
        create_app(ProductionConfig)


@pytest.mark.parametrize("key", _SECRET_KEYS)
def test_production_boot_refuses_short_secret(prod_secrets, key):
    prod_secrets(key, secrets.token_hex(15) + "z")  # 31 characters
    with pytest.raises(ConfigurationError, match=f"{key} is shorter than 32"):
        create_app(ProductionConfig)


@pytest.mark.parametrize("key", _SECRET_KEYS)
@pytest.mark.parametrize("marker", ["CHANGE", "placeholder", "Example", "dev-", "insecure"])
def test_production_boot_refuses_placeholder_shaped_secret(prod_secrets, key, marker):
    prod_secrets(key, marker + secrets.token_hex(20))
    with pytest.raises(ConfigurationError, match=f"{key} looks like a placeholder"):
        create_app(ProductionConfig)


def test_production_boot_refuses_value_copied_from_env_example(
    prod_secrets, monkeypatch, tmp_path
):
    """A marker-free value that appears in .env.example is still refused."""
    copied = secrets.token_hex(24)  # 48 chars, no placeholder marker
    example = tmp_path / ".env.example"
    example.write_text(f"# sample\nFLASK_ENV=production\nSOME_KEY='{copied}'\n")
    monkeypatch.setattr(_config, "ENV_EXAMPLE_PATH", example)

    prod_secrets("JWT_SECRET_KEY", copied)
    with pytest.raises(ConfigurationError, match="JWT_SECRET_KEY looks like a placeholder"):
        create_app(ProductionConfig)


def test_production_boot_refuses_every_real_env_example_secret(prod_secrets):
    """Each secret value shipped in backend/.env.example is refused.

    Values are read and compared, never printed."""
    values = _config._env_example_values()
    assert values, "backend/.env.example yielded no values"
    for key in _SECRET_KEYS:
        for value in values:
            prod_secrets(key, value)
            with pytest.raises(ConfigurationError):
                create_app(ProductionConfig)
        prod_secrets(key, _strong_secret())


def test_refusal_message_never_carries_the_value(prod_secrets):
    value = "change" + secrets.token_hex(20)
    prod_secrets("SECRET_KEY", value)
    with pytest.raises(ConfigurationError) as excinfo:
        create_app(ProductionConfig)
    assert value not in str(excinfo.value)


@pytest.mark.parametrize(
    "env, expected",
    [
        (None, "ProductionConfig"),
        ("production", "ProductionConfig"),
        ("development", "DevelopmentConfig"),
        ("testing", "TestingConfig"),
        ("prod", "ProductionConfig"),  # unknown name -> safe default
    ],
)
def test_get_config_defaults_to_production(monkeypatch, env, expected):
    if env is None:
        monkeypatch.delenv("FLASK_ENV", raising=False)
    else:
        monkeypatch.setenv("FLASK_ENV", env)
    assert get_config().__name__ == expected


def test_config_has_no_secret_or_db_password_fallbacks():
    """With the variables absent, the config carries None, not a literal.

    Runs in a fresh interpreter: importing app.config again inside this
    process (importlib.reload) would leave create_app bound to a stale
    ProductionConfig class, so a later default-production boot in the same
    process could skip validate(). load_dotenv is disabled in the child so
    backend/.env cannot repopulate the variables.
    """
    keys = (*_SECRET_KEYS, "DB_PASSWORD")
    env = {k: v for k, v in os.environ.items() if k not in keys}
    child = (
        "import dotenv; dotenv.load_dotenv = lambda *a, **kw: False\n"
        "import app.config as c\n"
        f"for key in {keys!r}:\n"
        "    assert getattr(c.Config, key) is None, key\n"
        "    assert getattr(c.ProductionConfig, key) is None, key\n"
        "print('NO_FALLBACKS')\n"
    )
    result = subprocess.run(
        [sys.executable, "-B", "-c", child],
        cwd=Path(_config.__file__).resolve().parents[1],
        env=env, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip() == "NO_FALLBACKS"
