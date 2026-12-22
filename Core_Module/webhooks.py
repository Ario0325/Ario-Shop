"""Shared HTTP client for outgoing n8n webhooks.

Both the auth module (OTP e-mails) and the cart module (invoice e-mail and
Telegram order alerts) talk to n8n Cloud through the same Cloudflare Worker
proxy. Keeping the transport in one place means timeout handling, logging and
configuration look-ups behave identically everywhere and are read from
``settings`` at call time (so ``override_settings`` and runtime config work).
"""
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def post_webhook(url, payload, *, secret='', label='n8n', timeout=None):
    """POST ``payload`` as JSON to ``url``.

    Returns ``True`` on a 2xx response and ``False`` on any failure. Delivery
    failures are logged, never raised: callers run inside request/background
    paths that must not break because an external automation is unavailable.
    """
    if not url:
        logger.warning('[%s] webhook URL is not configured; event=%s dropped',
                       label, payload.get('event') or payload.get('order_number') or '?')
        return False

    if timeout is None:
        timeout = getattr(settings, 'N8N_TIMEOUT_SECONDS', 20)

    headers = {'Content-Type': 'application/json'}
    if secret:
        headers['X-Webhook-Secret'] = secret

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=timeout)
        response.raise_for_status()
        return True
    except requests.exceptions.ConnectionError:
        logger.error('[%s] connection failed: %s', label, url)
    except requests.exceptions.Timeout:
        # n8n usually keeps running and delivers even though our client stopped
        # waiting, so a timeout is a warning rather than a hard failure.
        logger.warning(
            '[%s] timeout waiting for webhook (>%ss); upstream may still finish',
            label, timeout,
        )
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else '?'
        logger.error('[%s] HTTP error from upstream: %s', label, status)
    except Exception:
        logger.exception('[%s] unexpected webhook error', label)
    return False
