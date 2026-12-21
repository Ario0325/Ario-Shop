"""Diagnose order/invoice notification delivery (n8n webhooks via Cloudflare Worker).

Prints the active notification settings (secrets are shown only as a short
SHA-256 fingerprint), the latest orders, and any ``[n8n]`` / ``[telegram]``
lines from the web server log. Optional flags actually call the webhooks:

    python tools/notify_diag.py                 # report only
    python tools/notify_diag.py --probe         # POST {} to every webhook
    python tools/notify_diag.py --send-order 31 # send the real invoice payload
    python tools/notify_diag.py --send-telegram 31

Environment: ``~/pa.env`` is loaded when present (PythonAnywhere), otherwise
the repo's ``.env``.
"""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

PA_ENV = Path.home() / 'pa.env'
ENV_FILE = PA_ENV if PA_ENV.exists() else ROOT / '.env'
load_dotenv(ENV_FILE)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Ario_Shop.settings')

import django  # noqa: E402

django.setup()

import requests  # noqa: E402
from django.conf import settings  # noqa: E402

from Cart_Module.models import Order  # noqa: E402
from Cart_Module.services import N8nOrderService  # noqa: E402

DEFAULT_LOG = '/var/log/n8ncloudflare0325.pythonanywhere.com.error.log'


def fingerprint(value):
    if not value:
        return 'MISSING'
    digest = hashlib.sha256(value.encode('utf-8')).hexdigest()[:8]
    return f'len={len(value)} sha256={digest}'


def print_config():
    print('== env ==')
    print('env_file:', ENV_FILE)
    print('DEBUG:', settings.DEBUG)
    print('SITE_BASE_URL:', settings.SITE_BASE_URL)
    print('N8N_WEBHOOK_URL:', settings.N8N_WEBHOOK_URL or 'MISSING')
    print('N8N_ORDER_WEBHOOK_URL:', settings.N8N_ORDER_WEBHOOK_URL or 'MISSING')
    print('N8N_TELEGRAM_WEBHOOK_URL:', settings.N8N_TELEGRAM_WEBHOOK_URL or 'MISSING')
    print('N8N_WEBHOOK_SECRET:', fingerprint(settings.N8N_WEBHOOK_SECRET))
    print('N8N_ORDER_WEBHOOK_SECRET:', fingerprint(settings.N8N_ORDER_WEBHOOK_SECRET))
    print('N8N_SENDER_EMAIL:', settings.N8N_SENDER_EMAIL or 'MISSING')
    print('N8N_TIMEOUT_SECONDS:', settings.N8N_TIMEOUT_SECONDS)
    print('EMAIL_BACKEND:', settings.EMAIL_BACKEND)
    print('EMAIL_HOST_USER:', settings.EMAIL_HOST_USER or 'MISSING')
    print('EMAIL_HOST_PASSWORD:', fingerprint(settings.EMAIL_HOST_PASSWORD))


def print_orders(limit=10):
    print(f'== last {limit} orders ==')
    qs = Order.objects.order_by('-id')[:limit]
    for o in qs:
        print(
            f'#{o.pk} {o.order_number} status={o.status} email={o.email or "-"} '
            f'total={o.total} created={o.created_at:%Y-%m-%d %H:%M} updated={o.updated_at:%Y-%m-%d %H:%M}'
        )


def print_log(path, limit=30):
    p = Path(path)
    print(f'== log: {p} ==')
    if not p.exists():
        print('(log file not found)')
        return
    markers = ('[n8n]', '[telegram]', 'payment processing failed', 'order-notify')
    try:
        with p.open('r', encoding='utf-8', errors='replace') as fh:
            lines = [ln.rstrip('\n') for ln in fh if any(m in ln for m in markers)]
    except OSError as exc:
        print('(cannot read log:', exc, ')')
        return
    for ln in lines[-limit:]:
        print(ln[:400])


def post_json(label, url, payload):
    print(f'== POST {label} -> {url} ==')
    try:
        r = requests.post(url, json=payload, timeout=30)
        print('status:', r.status_code)
        print('body:', (r.text or '')[:800])
    except Exception as exc:  # noqa: BLE001
        print('request failed:', type(exc).__name__, exc)


def main(argv):
    print_config()
    print_orders()
    log_path = DEFAULT_LOG
    for i, a in enumerate(argv):
        if a == '--log' and i + 1 < len(argv):
            log_path = argv[i + 1]
    print_log(log_path)

    if '--probe' in argv:
        for label, url in (
            ('auth', settings.N8N_WEBHOOK_URL),
            ('order', settings.N8N_ORDER_WEBHOOK_URL),
            ('telegram', settings.N8N_TELEGRAM_WEBHOOK_URL),
        ):
            if url:
                post_json(label, url, {})

    for flag, builder in (
        ('--send-order', lambda o: (settings.N8N_ORDER_WEBHOOK_URL, N8nOrderService.build_order_payload(o))),
        ('--send-telegram', lambda o: (settings.N8N_TELEGRAM_WEBHOOK_URL, N8nOrderService.build_telegram_payload(o))),
    ):
        if flag in argv:
            order_id = argv[argv.index(flag) + 1]
            order = Order.objects.prefetch_related('items').filter(pk=order_id).first()
            if not order:
                print(f'order {order_id} not found')
                continue
            url, payload = builder(order)
            print('payload keys:', sorted(payload.keys()))
            print('customer_email:', payload.get('customer_email'))
            print('items:', len(payload.get('items', [])))
            post_json(flag, url, payload)


if __name__ == '__main__':
    main(sys.argv[1:])
