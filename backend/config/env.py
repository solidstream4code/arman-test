"""Read secrets from env vars, or from files (the *_FILE convention).

Kubernetes mounts Secrets as files (e.g. /run/secrets/arman/DJANGO_SECRET_KEY).
Setting DJANGO_SECRET_KEY_FILE=/run/secrets/arman/DJANGO_SECRET_KEY makes the app
read the value from that file, so the secret never becomes an environment variable.
Plain env vars (Docker Compose, Koyeb, local .env) keep working unchanged.
"""
import os
from pathlib import Path


def secret(name, default=None):
    """Return NAME from the file in NAME_FILE if set, else env var NAME, else default."""
    path = os.environ.get(f"{name}_FILE")
    if path:
        return Path(path).read_text().strip()
    return os.environ.get(name, default)
