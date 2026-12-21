"""PythonAnywhere WSGI configuration for Ario Shop.

Copy this file over PythonAnywhere's generated WSGI file after cloning the
repository (the web app is "Manual configuration" with Python 3.13):

    cp ~/Ario/deploy/pythonanywhere/wsgi.py \
       /var/www/n8ncloudflare0325_pythonanywhere_com_wsgi.py

Why the explicit virtualenv path?
    PythonAnywhere runs the app with its own uWSGI binary, so the virtualenv's
    site-packages directory is not added to sys.path automatically. Adding it
    here makes the packages installed in ~/Ario/venv (Django, whitenoise, ...)
    importable without relying on the Web tab's virtualenv setting.

Why pa.env instead of .env?
    Production secrets live in ~/pa.env, outside the git repository, so
    `git pull` never touches or overwrites them. .env in the repo is for local
    development only (DEBUG=True).
"""

import os
import sys

path = '/home/n8ncloudflare0325/Ario'
venv_site = '/home/n8ncloudflare0325/Ario/venv/lib/python3.13/site-packages'

for p in (path, venv_site):
    if p not in sys.path:
        sys.path.insert(0, p)

os.chdir(path)

# Load production environment from ~/pa.env (kept outside the git repo)
try:
    from dotenv import load_dotenv
    load_dotenv('/home/n8ncloudflare0325/pa.env')
except Exception:
    pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Ario_Shop.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
