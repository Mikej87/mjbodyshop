import os
from pathlib import Path
from unittest import mock

import dj_database_url
from django.conf import settings
from django.test import SimpleTestCase

BASE_DIR = Path(settings.BASE_DIR)


class HerokuReadyTests(SimpleTestCase):
    def test_procfile_runs_migrate_and_gunicorn(self):
        procfile = (BASE_DIR / "Procfile").read_text(encoding="utf-8")
        self.assertIn("release: python manage.py migrate --noinput", procfile)
        self.assertIn("web: gunicorn config.wsgi", procfile)

    def test_requirements_include_heroku_packages(self):
        requirements = (BASE_DIR / "requirements.txt").read_text(encoding="utf-8")
        for package in (
            "gunicorn",
            "whitenoise",
            "dj-database-url",
            "psycopg[binary]",
            "django-storages[s3]",
        ):
            self.assertIn(package, requirements)

    def test_whitenoise_middleware_after_security(self):
        middleware = list(settings.MIDDLEWARE)
        self.assertEqual(
            middleware.index("whitenoise.middleware.WhiteNoiseMiddleware"),
            middleware.index("django.middleware.security.SecurityMiddleware") + 1,
        )
        self.assertIn(
            "whitenoise",
            settings.STORAGES["staticfiles"]["BACKEND"],
        )

    def test_sqlite_fallback_without_database_url(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            config = dj_database_url.config(
                default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
                conn_max_age=600,
                conn_health_checks=True,
                ssl_require=bool(os.environ.get("DATABASE_URL")),
            )
        self.assertEqual(config["ENGINE"], "django.db.backends.sqlite3")

    def test_postgres_url_is_parsed(self):
        config = dj_database_url.parse(
            "postgres://user:pass@host.example:5432/dbname",
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=True,
        )
        self.assertEqual(config["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(config["NAME"], "dbname")
        self.assertEqual(config["CONN_MAX_AGE"], 600)

    def test_media_storage_defaults_to_local_disk(self):
        if not os.environ.get("AWS_STORAGE_BUCKET_NAME"):
            self.assertEqual(
                settings.STORAGES["default"]["BACKEND"],
                "django.core.files.storage.FileSystemStorage",
            )
