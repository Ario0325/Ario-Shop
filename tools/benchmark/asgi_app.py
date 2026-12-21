"""Local benchmark ASGI entrypoint (production-mode settings + /media/ serving).

Why this exists: waitress on Windows uses select() and crashes with
"too many file descriptors" once a test opens ~500 keep-alive connections,
so it cannot host the 500/2000-user levels. uvicorn uses asyncio (Proactor on
Windows, no FD_SETSIZE limit) and runs the Django WSGI app in a thread pool
(a2wsgi), which models a threaded WSGI host such as uWSGI/gunicorn.

PythonAnywhere maps /media/ to ~/Ario/media in the Web tab, so we wrap the app
with WhiteNoise to serve uploaded media during local benchmarking only.

Run:
  DEBUG=False SECURE_SSL_REDIRECT=False SITE_BASE_URL=http://127.0.0.1:8001 \
  DJANGO_SECRET_KEY=... python -m uvicorn tools.benchmark.asgi_app:app \
      --host 127.0.0.1 --port 8001 --limit-concurrency 4096 --backlog 4096 \
      --timeout-keep-alive 30 --log-level warning
"""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Ario_Shop.settings")

import django  # noqa: E402

django.setup()

from a2wsgi import WSGIMiddleware  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402
from whitenoise import WhiteNoise  # noqa: E402

wsgi_app = get_wsgi_application()
_wn = WhiteNoise(wsgi_app)
_wn.add_files(str(settings.MEDIA_ROOT), prefix="media/")
app = WSGIMiddleware(_wn)
