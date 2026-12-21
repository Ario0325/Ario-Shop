"""Local benchmark WSGI entrypoint (production-mode settings + /media/ serving).

PythonAnywhere maps /media/ to ~/Ario/media in the Web tab, but the local
waitress server does not, so we wrap the Django WSGI app with WhiteNoise to
serve uploaded media files during local benchmarking only.

Run:
  DEBUG=False SECURE_SSL_REDIRECT=False ... python -m waitress \
      --listen=127.0.0.1:8001 --threads=8 --call tools.benchmark.prod_wsgi:make_app
"""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Ario_Shop.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402
from whitenoise import WhiteNoise  # noqa: E402


def make_app():
    app = get_wsgi_application()
    wn = WhiteNoise(app)
    wn.add_files(str(settings.MEDIA_ROOT), prefix="media/")
    return wn
