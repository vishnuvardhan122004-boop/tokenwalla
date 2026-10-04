"""The `to` number Meta is handed, and the one patient it used to lose.

`send_template` normalised with `if not to.startswith('91'): to = f'91{to}'`.
A valid Indian mobile can itself begin with 91 — `tokenwalla.utils.MOBILE_RE`
is `^[6-9][0-9]{9}$`, which permits 9123456789 — so that check read the
subscriber's own first two digits as a country code, decided the number was
already international, and sent Meta ten digits it cannot route.

It failed silently in both directions that matter: `send_template` logs and
returns rather than raising, and the patient simply never heard from us. No
exception, no retry, no row in a failure report — just a booking confirmation
that never arrived, for every patient whose number happens to start with 91.
"""
from unittest import mock

from django.test import TestCase, override_settings

from tokenwalla.utils import whatsapp_recipient


class WhatsAppRecipientTests(TestCase):
    def test_a_bare_ten_digit_number_gets_the_country_code(self):
        self.assertEqual(whatsapp_recipient('9876543210'), '919876543210')

    def test_a_ten_digit_number_starting_with_91_also_gets_it(self):
        # The regression. 9123456789 is a perfectly ordinary mobile.
        self.assertEqual(whatsapp_recipient('9123456789'), '919123456789')
        self.assertEqual(whatsapp_recipient('9100000001'), '919100000001')

    def test_an_already_international_number_is_left_alone(self):
        self.assertEqual(whatsapp_recipient('919876543210'), '919876543210')
        self.assertEqual(whatsapp_recipient('919123456789'), '919123456789')

    def test_formatting_is_stripped_before_the_length_is_judged(self):
        # '+91 91234 56789' is 12 digits once cleaned — already international.
        self.assertEqual(whatsapp_recipient('+91 91234 56789'), '919123456789')
        # ' 91234 56789 ' is 10 — national, so it takes the country code.
        self.assertEqual(whatsapp_recipient(' 9123 456789 '), '919123456789')

    def test_an_unexpected_length_is_not_given_an_invented_country_code(self):
        # Better to hand Meta something it rejects than to guess.
        self.assertEqual(whatsapp_recipient('12345'), '12345')
        self.assertEqual(whatsapp_recipient(''), '')
        self.assertEqual(whatsapp_recipient(None), '')


@override_settings(DEBUG=False, WHATSAPP_ACCESS_TOKEN='tok')
class SendTemplateUsesTheNormalisedNumberTests(TestCase):
    """The unit above is only worth anything if send_template actually calls it."""

    @mock.patch('notifications.whatsapp.requests.post')
    def test_the_payload_carries_the_country_code_for_a_91_number(self, post):
        post.return_value = mock.Mock(
            status_code=200,
            json=lambda: {'messages': [{'id': 'wamid.TEST'}]},
        )
        from notifications.whatsapp import send_template

        send_template(to_mobile='9123456789', template_name='t', params=['x'])

        _, kwargs = post.call_args
        self.assertEqual(kwargs['json']['to'], '919123456789')
