"""Every 5xx the API answers reaches Sentry, so Vishnu hears about a failed
button before a hospital, shop or patient tells him.

Sentry already catches a crash and any `logger.error` we write, but it ignores
Django's own "Bad Gateway: /api/..." line (`django.request`). A view that
catches its own failure and returns a 502 — the shop Cancel on 2026-11-21, when
Razorpay refused every refund — was therefore invisible. This logs each such
response once, on a logger Sentry does listen to.

Only the method, path and status: no body, no query string (a shop's search
carries a patient's mobile), nothing from the user.
"""
import logging

logger = logging.getLogger('tokenwalla.errors')


class AlertOn5xxMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # A crash is already its own Sentry event; don't send it twice.
        if response.status_code >= 500 and not getattr(request, '_crashed', False):
            logger.error('API %s %s answered %s', request.method, request.path,
                         response.status_code)
        return response

    def process_exception(self, request, exception):
        request._crashed = True
