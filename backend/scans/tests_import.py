"""
Bulk test import from a CSV price list — /api/scans/import-preview/ and
/api/scans/import/.

Two layers: the pure parser (scans.importer) is tested directly with bytes in and
dicts out; the endpoints are tested for what only they can break — who may use
which centre, that a preview writes nothing, that an import is all-or-nothing and
idempotent, and that no import can ever produce a FULL-collection test.

No threads or notifications are involved, so nothing needs patching.
"""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import QuerySet
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from hospitals.models import Hospital
from scans import importer
from scans.models import Scan
from scans.serializers import ScanSerializer
from scans.tests_scan_api import ScanApiMixin

User = get_user_model()
PREVIEW = '/api/scans/import-preview/'
IMPORT = '/api/scans/import/'


def preview(raw, existing=()):
    """Parse CSV text/bytes and return the preview payload."""
    return importer.build_preview(raw.encode() if isinstance(raw, str) else raw, existing)


def price_csv(cell):
    """A one-row file whose Price cell is `cell`, CSV-quoted so '1,200' stays one cell."""
    return 'Name,Price\nT,"' + cell.replace('"', '""') + '"\n'


def only_row(raw):
    rows = preview(raw)['rows']
    assert len(rows) == 1, rows
    return rows[0]


# ── The parser ────────────────────────────────────────────────────────────────

class ParserTests(TestCase):
    def test_heading_aliases_and_a_quoted_comma_in_the_name(self):
        row = only_row(
            ' TEST NAME ,Category,Rate,Minutes,Fasting\n'
            '"Thyroid Profile (T3, T4, TSH)",Blood Test,600,10,No food for 8 hours\n')
        self.assertEqual(row['name'], 'Thyroid Profile (T3, T4, TSH)')
        self.assertEqual(row['modality'], 'Blood Test')
        self.assertEqual(row['price'], 600)
        self.assertEqual(row['duration_minutes'], 10)
        self.assertEqual(row['prep_instructions'], 'No food for 8 hours')
        self.assertEqual((row['status'], row['errors']), ('new', []))

    def test_every_documented_alias_is_understood(self):
        for field, headings in importer._ALIASES.items():
            for heading in headings:
                with self.subTest(heading=heading):
                    self.assertEqual(importer._FIELD_BY_HEADING[importer._key(heading)], field)
        # And the template's own headings, which are what most files will use.
        row = only_row('Name,Type,Price,Duration (min),Before you come\nMRI Brain,MRI,4500,45,No metal\n')
        self.assertEqual((row['name'], row['modality'], row['price'], row['duration_minutes']),
                         ('MRI Brain', 'MRI', 4500, 45))

    def test_only_name_and_price_are_required(self):
        row = only_row('Name,Price\nX-Ray Chest,400\n')
        self.assertEqual((row['status'], row['modality'], row['prep_instructions']), ('new', '', ''))
        self.assertEqual(row['duration_minutes'], 15)         # blank => model default

    def test_price_cleaning(self):
        for raw, expected in [
            ('450', 450), ('1,200', 1200), ('Rs. 450', 450),
            ('Rs.450', 450), ('Rs 450', 450), ('INR 450', 450), ('₹450', 450),
            ('₹ 1,200', 1200), ('450.00', 450), ('450/-', 450), ('0', 0),
            ('1000000', 1000000), ('1,00,000', 100000), ('1,200.00', 1200),
            ('0' * 5000 + '5', 5),
        ]:
            with self.subTest(raw=raw[:12]):
                row = only_row(price_csv(raw))
                self.assertEqual((row['price'], row['status']), (expected, 'new'), row)

    def test_a_blank_price_is_invalid_and_never_becomes_zero(self):
        for raw in ('', '   ', 'Rs.', '\u20b9', 'INR'):
            with self.subTest(raw=raw):
                row = only_row(price_csv(raw))
                self.assertEqual(row['status'], 'invalid')
                self.assertIsNone(row['price'])
                self.assertEqual(row['errors'], ['Price is missing.'])

    def test_fractional_negative_text_and_huge_prices_are_invalid(self):
        for raw in ('450.50', '0.5', '-100', '-0', 'free', 'call us', '4,5,x', '1000001',
                    '99999999999999999999'):
            with self.subTest(raw=raw):
                row = only_row(price_csv(raw))
                self.assertEqual(row['status'], 'invalid', row)
                self.assertIsNone(row['price'])
                self.assertEqual(len(row['errors']), 1)

    def test_a_decimal_comma_is_invalid_not_a_hundred_times_the_price(self):
        """Excel in a comma-decimal locale writes 350 as "350,00"; stripping the
        comma would have listed it at Rs 35,000, ticked and ready to add."""
        for raw in ('350,00', '450,50', '99,5', '1,2', '1200,'):
            with self.subTest(raw=raw):
                row = only_row(price_csv(raw))
                self.assertEqual(row['status'], 'invalid', row)
                self.assertIsNone(row['price'])
        row = only_row('Name;Price\nT;350,00\n')           # the semicolon-locale case
        self.assertEqual((row['status'], row['price']), ('invalid', None))

    def test_a_huge_run_of_digits_is_invalid_and_never_a_crash(self):
        """Python refuses int() past 4,300 digits; a 1 MB file easily holds a cell
        that long, and that used to be a 500 for any logged-in centre."""
        self.assertEqual(only_row(price_csv('9' * 5000))['status'], 'invalid')
        self.assertEqual(only_row(price_csv('0' * 5000))['price'], 0)
        for raw in ('9' * 5000, '0' * 5000, '0' * 5000 + '601'):
            with self.subTest(raw=raw[:10]):
                row = only_row(f'Name,Price,Duration\nT,100,{raw}\n')
                self.assertEqual(row['status'], 'invalid')
                self.assertIsNone(row['duration_minutes'])
        row = only_row('Name,Price,Duration\nT,100,' + '0' * 5000 + '45\n')
        self.assertEqual((row['status'], row['duration_minutes']), ('new', 45))

    def test_nul_characters_are_dropped_so_preview_and_import_agree(self):
        row = only_row('Name,Price,Prep\n"T\x00x",100,"no\x00 food"\n')
        self.assertEqual((row['name'], row['prep_instructions'], row['status']),
                         ('Tx', 'no food', 'new'))

    def test_exists_ignores_unicode_composition(self):
        precomposed, combining = 'Café Panel', 'Café Panel'
        rows = preview(f'Name,Price\n{combining},100\n', existing=[precomposed])['rows']
        self.assertEqual(rows[0]['status'], 'exists')
        rows = preview(f'Name,Price\n{precomposed},100\n{combining},100\n')['rows']
        self.assertEqual([r['status'] for r in rows], ['new', 'invalid'])

    def test_duration_rules(self):
        for raw, expected in [('', 15), ('30', 30), ('30.0', 30), ('45 min', 45),
                              ('1 mins', 1), ('600', 600)]:
            with self.subTest(raw=raw):
                row = only_row(f'Name,Price,Duration\nT,100,{raw}\n')
                self.assertEqual((row['duration_minutes'], row['status']), (expected, 'new'))
        for raw in ('0', '601', '-5', '12.5', 'long', 'an hour'):
            with self.subTest(raw=raw):
                row = only_row(f'Name,Price,Duration\nT,100,{raw}\n')
                self.assertEqual(row['status'], 'invalid')
                self.assertIsNone(row['duration_minutes'])

    def test_length_limits(self):
        self.assertEqual(only_row(f'Name,Price\n{"n" * 200},1\n')['status'], 'new')
        self.assertEqual(only_row(f'Name,Price\n{"n" * 201},1\n')['status'], 'invalid')
        self.assertEqual(only_row(f'Name,Price,Type\nT,1,{"t" * 100}\n')['status'], 'new')
        self.assertEqual(only_row(f'Name,Price,Type\nT,1,{"t" * 101}\n')['status'], 'invalid')
        self.assertEqual(only_row(f'Name,Price,Prep\nT,1,{"p" * 2000}\n')['status'], 'new')
        # Refused, not clipped: half a fasting instruction is worse than none.
        row = only_row(f'Name,Price,Prep\nT,1,{"p" * 2001}\n')
        self.assertEqual(row['status'], 'invalid')

    def test_a_missing_name_is_invalid(self):
        row = only_row('Name,Price\n,100\n')
        self.assertEqual((row['status'], row['errors']), ('invalid', ['Name is missing.']))

    def test_an_excel_ansi_file_is_read(self):
        """Excel on Windows saves 'CSV' as cp1252, not UTF-8. The en dash is one
        byte there (0x96) and not valid UTF-8 at all."""
        raw = 'Name,Price\nVitamin B12 – Serum,700\n'.encode('cp1252')
        with self.assertRaises(UnicodeDecodeError):
            raw.decode('utf-8')
        self.assertEqual(only_row(raw)['name'], 'Vitamin B12 – Serum')

    def test_a_utf8_file_with_bom_and_a_rupee_heading_is_read(self):
        row = only_row('Name,Price (₹)\nCBC,350\n'.encode('utf-8-sig'))
        self.assertEqual((row['name'], row['price']), ('CBC', 350))

    def test_a_semicolon_separated_file_is_read(self):
        row = only_row('Name;Price;Type\nCBC;350;Blood\n')
        self.assertEqual((row['name'], row['price'], row['modality']), ('CBC', 350, 'Blood'))

    def test_blank_rows_are_skipped_and_row_numbers_are_file_lines(self):
        out = preview(
            'Name,Price\n'          # 1
            'First,100\n'           # 2
            '\n'                    # 3  blank
            ',\n'                   # 4  Excel's empty-but-comma'd row
            '  , \n'                # 5
            'Second,200\n'          # 6
            ',,,\n')                # 7  trailing
        self.assertEqual([(r['row'], r['name']) for r in out['rows']], [(2, 'First'), (6, 'Second')])
        self.assertEqual(out['counts'], {'new': 2, 'exists': 0, 'invalid': 0})

    def test_row_number_is_where_a_multiline_cell_starts(self):
        out = preview(
            'Name,Price,Prep\n'                        # 1
            'MRI,4500,"Remove metal\nand jewellery"\n'  # 2-3
            'CT,3000,\n')                              # 4
        self.assertEqual([r['row'] for r in out['rows']], [2, 4])
        self.assertEqual(out['rows'][0]['prep_instructions'], 'Remove metal\nand jewellery')

    def test_short_rows_are_padded(self):
        row = only_row('Name,Type,Price\nCBC\n')
        self.assertEqual(row['status'], 'invalid')
        self.assertEqual(row['errors'], ['Price is missing.'])

    def test_exists_ignores_case_and_internal_whitespace(self):
        out = preview('Name,Price\n  mri   BRAIN ,100\nX-Ray,100\n', existing=['MRI Brain'])
        self.assertEqual([r['status'] for r in out['rows']], ['exists', 'new'])
        self.assertEqual(out['counts'], {'new': 1, 'exists': 1, 'invalid': 0})
        self.assertEqual(out['rows'][0]['name'], 'mri BRAIN')   # whitespace collapsed

    def test_a_name_repeated_in_the_file_keeps_the_first_only(self):
        out = preview('Name,Price\nCBC,100\ncbc ,200\nCBC,300\nLFT,400\n')
        self.assertEqual([r['status'] for r in out['rows']], ['new', 'invalid', 'invalid', 'new'])
        self.assertEqual(out['rows'][1]['errors'], ['Repeated in this file'])
        self.assertEqual(out['counts'], {'new': 2, 'exists': 0, 'invalid': 2})

    def test_missing_required_columns(self):
        for raw in ('Name,Type\nCBC,Blood\n', 'Price,Type\n100,Blood\n', 'foo,bar\n1,2\n', ''):
            with self.subTest(raw=raw):
                with self.assertRaises(importer.ImportFileError) as cm:
                    preview(raw)
                self.assertIn('expected columns: Name, Price (Type, Duration (min), '
                              'Before you come optional)', str(cm.exception))

    def test_a_file_with_headings_only_is_refused(self):
        with self.assertRaises(importer.ImportFileError):
            preview('Name,Price\n')

    def test_the_row_cap_counts_data_rows_only(self):
        rows = ''.join(f'T{i},{i}\n' for i in range(300))
        self.assertEqual(len(preview('Name,Price\n' + rows + '\n\n,\n')['rows']), 300)
        with self.assertRaises(importer.ImportFileError) as cm:
            preview('Name,Price\n' + rows + 'One more,1\n')
        self.assertIn('300', str(cm.exception))

    def test_file_checks(self):
        importer.check_file('Tests.CSV', 10)                         # case-insensitive
        for name in ('tests.xlsx', 'TESTS.XLS', 'tests.xlsm'):
            with self.subTest(name=name):
                with self.assertRaises(importer.ImportFileError) as cm:
                    importer.check_file(name, 10)
                self.assertEqual(str(cm.exception), importer.EXCEL_MESSAGE)
        for name in ('tests.pdf', 'tests.txt', 'tests', ''):
            with self.subTest(name=name):
                with self.assertRaises(importer.ImportFileError):
                    importer.check_file(name, 10)
        with self.assertRaises(importer.ImportFileError):
            importer.check_file('tests.csv', importer.MAX_BYTES + 1)
        importer.check_file('tests.csv', importer.MAX_BYTES)


# ── The endpoints ─────────────────────────────────────────────────────────────

def csv_upload(text, name='tests.csv'):
    data = text.encode() if isinstance(text, str) else text
    return SimpleUploadedFile(name, data, content_type='text/csv')


class ImportApiMixin(ScanApiMixin):
    def make_world(self):
        # DRF's per-user throttle (300/min) counts in the shared test cache, and a
        # rolled-back TestCase hands the next test the same user ids. ~70 endpoint
        # tests in a minute would otherwise burn the budget and 429 the older scans
        # tests that run after them. Same remedy as users/tests_sessions.py.
        cache.clear()
        return super().make_world()

    def bearer(self, user):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
        return c

    def admin_client(self):
        return self.bearer(User.objects.create(
            username='adm-imp', mobile='9000000690', role='admin', is_staff=True))

    def patient_client(self, last_name=''):
        return self.bearer(User.objects.create(
            username='pat-imp', mobile='9000000691', role='patient', last_name=last_name))

    def post_preview(self, client, centre, text='Name,Price\nX-Ray Chest,400\n', **kw):
        return client.post(PREVIEW, {'center': centre.id, 'file': csv_upload(text, **kw)},
                           format='multipart')

    def post_import(self, client, centre, rows):
        return client.post(IMPORT, {'center': centre.id, 'rows': rows}, format='json')

    def row(self, name='X-Ray Chest', **kw):
        return {'name': name, 'modality': 'X-Ray', 'price': 400, 'duration_minutes': 15,
                'prep_instructions': '', **kw}

    def count(self, centre=None):
        return Scan.objects.filter(center=centre or self.centre).count()


class PreviewApiTests(ImportApiMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.client_ = self.centre_client(self.centre)

    def test_anonymous_gets_401(self):
        self.assertEqual(self.post_preview(APIClient(), self.centre).status_code, 401)

    def test_a_patient_gets_403(self):
        self.assertEqual(self.post_preview(self.patient_client(), self.centre).status_code, 403)

    def test_a_patient_whose_last_name_is_the_centre_id_still_gets_403(self):
        """last_name is an ordinary profile field and is also how a centre account
        is matched to its centre, so only IsHospitalStaff stops this patient."""
        res = self.post_preview(self.patient_client(str(self.centre.id)), self.centre)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['detail'], 'Hospital staff access required.')

    def test_another_centres_account_gets_403(self):
        res = self.post_preview(self.client_, self.other_centre)
        self.assertEqual(res.status_code, 403)
        self.assertIn('message', res.json())

    def test_admin_may_preview_any_centre(self):
        self.assertEqual(self.post_preview(self.admin_client(), self.other_centre).status_code, 200)

    def test_the_response_shape_and_that_nothing_is_saved(self):
        before = Scan.objects.count()
        res = self.post_preview(
            self.client_, self.centre,
            'Name,Type,Price,Duration (min),Before you come\n'
            'MRI Brain,MRI,4500,45,No metal\n'          # exists
            'CT Head,CT,"Rs. 3,000",\n'                 # new
            'Bad,CT,abc,,\n')                           # invalid
        self.assertEqual(res.status_code, 200, res.content)
        body = res.json()
        self.assertEqual(body['counts'], {'new': 1, 'exists': 1, 'invalid': 1})
        self.assertEqual([r['status'] for r in body['rows']], ['exists', 'new', 'invalid'])
        self.assertEqual([r['row'] for r in body['rows']], [2, 3, 4])
        self.assertEqual(
            set(body['rows'][1]),
            {'row', 'name', 'modality', 'price', 'duration_minutes', 'prep_instructions',
             'status', 'errors'})
        self.assertEqual(body['rows'][1]['price'], 3000)
        self.assertEqual(Scan.objects.count(), before)

    def test_exists_is_per_centre(self):
        """Another centre listing 'CT Chest' must not block this one."""
        body = self.post_preview(self.client_, self.centre,
                                 'Name,Price\nct chest,100\n').json()
        self.assertEqual(body['rows'][0]['status'], 'new')

    def test_an_excel_workbook_gets_the_helpful_message(self):
        for name in ('prices.xlsx', 'prices.xls'):
            with self.subTest(name=name):
                res = self.post_preview(self.client_, self.centre, b'PK\x03\x04', name=name)
                self.assertEqual(res.status_code, 400)
                self.assertEqual(res.json()['message'], importer.EXCEL_MESSAGE)

    def test_other_file_types_are_refused(self):
        res = self.post_preview(self.client_, self.centre, b'%PDF-1.4', name='prices.pdf')
        self.assertEqual(res.status_code, 400)
        self.assertIn('.csv', res.json()['message'])

    def test_a_file_over_1mb_is_refused(self):
        big = b'Name,Price\n' + b'a,1\n' * 300000
        self.assertGreater(len(big), importer.MAX_BYTES)
        res = self.post_preview(self.client_, self.centre, big)
        self.assertEqual(res.status_code, 400)
        self.assertIn('1 MB', res.json()['message'])

    def test_more_than_300_rows_is_refused(self):
        text = 'Name,Price\n' + ''.join(f'T{i},1\n' for i in range(301))
        res = self.post_preview(self.client_, self.centre, text)
        self.assertEqual(res.status_code, 400)
        self.assertIn('300', res.json()['message'])

    def test_missing_columns_is_a_400_with_the_expected_list(self):
        res = self.post_preview(self.client_, self.centre, 'Name,Type\nCBC,Blood\n')
        self.assertEqual(res.status_code, 400)
        self.assertIn('expected columns: Name, Price', res.json()['message'])

    def test_no_file_is_a_400(self):
        res = self.client_.post(PREVIEW, {'center': self.centre.id}, format='multipart')
        self.assertEqual(res.status_code, 400)

    def test_a_centre_that_sells_no_scans_is_refused_up_front(self):
        res = self.post_preview(self.centre_client(self.hospital), self.hospital)
        self.assertEqual(res.status_code, 400)
        self.assertIn('message', res.json())


class ImportApiTests(ImportApiMixin, TestCase):
    def setUp(self):
        self.make_world()
        self.client_ = self.centre_client(self.centre)

    # ── who may import where ──
    def test_anonymous_gets_401(self):
        res = self.post_import(APIClient(), self.centre, [self.row()])
        self.assertEqual(res.status_code, 401)
        self.assertEqual(self.count(), 2)

    def test_a_patient_gets_403(self):
        res = self.post_import(self.patient_client(), self.centre, [self.row()])
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.count(), 2)

    def test_a_patient_whose_last_name_is_the_centre_id_still_gets_403(self):
        res = self.post_import(self.patient_client(str(self.centre.id)), self.centre, [self.row()])
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()['detail'], 'Hospital staff access required.')
        self.assertEqual(self.count(), 2)

    def test_another_centres_account_gets_403_and_nothing_is_created(self):
        res = self.post_import(self.client_, self.other_centre, [self.row('Sneaky')])
        self.assertEqual(res.status_code, 403)
        self.assertIn('message', res.json())
        self.assertFalse(Scan.objects.filter(name='Sneaky').exists())

    def test_admin_may_import_into_any_centre(self):
        res = self.post_import(self.admin_client(), self.other_centre, [self.row('Admin Added')])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertTrue(Scan.objects.filter(center=self.other_centre, name='Admin Added').exists())

    def test_a_centre_that_sells_no_scans_gets_400_and_nothing_is_created(self):
        res = self.post_import(self.centre_client(self.hospital), self.hospital, [self.row()])
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Scan.objects.filter(center=self.hospital).count(), 0)

    def test_a_capability_still_pending_does_not_count(self):
        from hospitals.models import Hospital
        self.centre.svc_scans = Hospital.CAP_PENDING
        self.centre.save(update_fields=['svc_scans'])
        res = self.post_import(self.client_, self.centre, [self.row()])
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.count(), 2)

    # ── what gets created ──
    def test_created_tests_are_walk_in_and_service_only(self):
        res = self.post_import(self.client_, self.centre, [
            self.row('X-Ray Chest', price=400, duration_minutes=20, prep_instructions='Remove jewellery'),
            self.row('Lipid Profile', modality='Blood Test', price='650'),
        ])
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertEqual((body['created'], body['skipped']), (2, []))
        self.assertEqual(len(body['scans']), 2)
        xray = Scan.objects.get(center=self.centre, name='X-Ray Chest')
        self.assertEqual((xray.price, xray.duration_minutes, xray.modality, xray.prep_instructions),
                         (400, 20, 'X-Ray', 'Remove jewellery'))
        lipid = Scan.objects.get(center=self.centre, name='Lipid Profile')
        self.assertEqual(lipid.price, 650)                    # "650" from an edited input
        for s in (xray, lipid):
            self.assertEqual(s.slots, [])
            self.assertEqual(s.days, [])
            self.assertTrue(s.available)
            self.assertEqual(s.payment_collection_mode, Scan.COLLECT_SERVICE_ONLY)
        self.assertEqual(body['scans'][0]['payment_collection_mode'], 'SERVICE_ONLY')
        self.assertEqual(body['scans'][0]['center'], self.centre.id)

    def test_a_client_can_never_import_a_full_collection_test(self):
        """The mode, slots and every other model field are NOT read from a row."""
        res = self.post_import(self.client_, self.centre, [self.row(
            'Sneaky FULL', payment_collection_mode='FULL', slots=['09:00 AM'], days=['Mon'],
            available=False, max_per_slot=50, view_count=999, center=self.other_centre.id)])
        self.assertEqual(res.status_code, 201, res.content)
        s = Scan.objects.get(name='Sneaky FULL')
        self.assertEqual(s.payment_collection_mode, 'SERVICE_ONLY')
        self.assertEqual((s.slots, s.days, s.available, s.max_per_slot, s.view_count),
                         ([], [], True, 1, 0))
        self.assertEqual(s.center_id, self.centre.id)

    def test_blank_duration_takes_the_default(self):
        self.post_import(self.client_, self.centre,
                         [self.row('A', duration_minutes=None), self.row('B', duration_minutes='')])
        self.assertEqual(
            list(Scan.objects.filter(name__in=['A', 'B']).values_list('duration_minutes', flat=True)),
            [15, 15])

    def test_names_are_tidied(self):
        self.post_import(self.client_, self.centre, [self.row('  Chest   X-Ray ')])
        self.assertTrue(Scan.objects.filter(center=self.centre, name='Chest X-Ray').exists())

    def test_another_centres_same_name_does_not_block(self):
        res = self.post_import(self.client_, self.centre, [self.row('CT Chest')])
        self.assertEqual(res.json()['created'], 1)

    def test_a_preview_then_import_round_trip(self):
        rows = self.post_preview(
            self.client_, self.centre,
            'Name,Type,Price,Duration (min),Before you come\n'
            'MRI Brain,MRI,4500,45,x\n'
            '"Thyroid Profile (T3, T4, TSH)",Blood Test,"Rs. 1,200",10,Fasting\n'
        ).json()['rows']
        new = [r for r in rows if r['status'] == 'new']
        res = self.post_import(self.client_, self.centre, new)      # rows straight back
        self.assertEqual(res.status_code, 201, res.content)
        t = Scan.objects.get(name='Thyroid Profile (T3, T4, TSH)')
        self.assertEqual((t.price, t.duration_minutes, t.prep_instructions), (1200, 10, 'Fasting'))

    # ── all-or-nothing ──
    def test_one_invalid_row_creates_nothing(self):
        res = self.post_import(self.client_, self.centre, [
            self.row('Good One'), self.row('Bad Price', price=-5), self.row('Good Two')])
        self.assertEqual(res.status_code, 400)
        body = res.json()
        self.assertIn('message', body)
        self.assertEqual([(e['index'], e['name']) for e in body['errors']], [(1, 'Bad Price')])
        self.assertIn('price', body['errors'][0]['errors'])
        self.assertEqual(self.count(), 2)
        self.assertFalse(Scan.objects.filter(name__in=['Good One', 'Good Two']).exists())

    def test_every_bad_row_is_reported_not_just_the_first(self):
        res = self.post_import(self.client_, self.centre, [
            self.row('A', price=None), self.row('B'), self.row('', price=5), 'not a row'])
        self.assertEqual([e['index'] for e in res.json()['errors']], [0, 2, 3])

    def test_a_missing_price_is_never_zero(self):
        for label, row in [
            ('omitted', {'name': 'NoPrice'}),
            ('null', self.row('NoPrice', price=None)),
            ('empty', self.row('NoPrice', price='')),
            ('blank', self.row('NoPrice', price='  ')),
        ]:
            with self.subTest(label):
                res = self.post_import(self.client_, self.centre, [row])
                self.assertEqual(res.status_code, 400, res.content)
                self.assertIn('price', res.json()['errors'][0]['errors'])
        self.assertFalse(Scan.objects.filter(name='NoPrice').exists())

    def test_bad_values_are_refused_server_side(self):
        for label, row in [
            ('fractional price', self.row(price=450.5)),
            ('fractional string', self.row(price='450.50')),
            ('negative price', self.row(price=-1)),
            ('text price', self.row(price='free')),
            ('boolean price', self.row(price=True)),
            ('price over cap', self.row(price=1000001)),
            ('zero minutes', self.row(duration_minutes=0)),
            ('601 minutes', self.row(duration_minutes=601)),
            ('text minutes', self.row(duration_minutes='long')),
            ('blank name', self.row(name='  ')),
            ('long name', self.row(name='n' * 201)),
            ('long type', self.row(modality='t' * 101)),
            ('long prep', self.row(prep_instructions='p' * 2001)),
        ]:
            with self.subTest(label):
                res = self.post_import(self.client_, self.centre, [row])
                self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(self.count(), 2)

    def test_zero_is_an_allowed_price(self):
        res = self.post_import(self.client_, self.centre, [self.row('Free Screening', price=0)])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Scan.objects.get(name='Free Screening').price, 0)

    def test_the_request_itself_is_validated(self):
        too_many = [self.row(f'T{i}') for i in range(301)]
        for label, rows in [('missing', None), ('empty', []), ('not a list', 'x'),
                            ('too many', too_many)]:
            with self.subTest(label):
                payload = {'center': self.centre.id}
                if rows is not None:
                    payload['rows'] = rows
                res = self.client_.post(IMPORT, payload, format='json')
                self.assertEqual(res.status_code, 400, res.content)
        self.assertEqual(self.count(), 2)
        res = self.client_.post(IMPORT, [1, 2], format='json')       # body not an object
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.count(), 2)

    def test_exactly_300_rows_is_allowed(self):
        res = self.post_import(self.client_, self.centre, [self.row(f'T{i}') for i in range(300)])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['created'], 300)

    # ── duplicates and idempotency ──
    def test_an_existing_test_is_skipped_and_left_untouched(self):
        before = (self.mri.price, self.mri.duration_minutes, self.mri.prep_instructions,
                  self.mri.slots, self.mri.days, self.mri.modality)
        res = self.post_import(self.client_, self.centre, [
            self.row('  mri   BRAIN ', modality='Changed', price=1, duration_minutes=99,
                     prep_instructions='Changed'),
            self.row('Fresh Scan')])
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertEqual(body['created'], 1)
        self.assertEqual(len(body['skipped']), 1)
        self.assertEqual(body['skipped'][0]['reason'], 'Already listed')
        self.assertEqual(body['skipped'][0]['name'], 'mri BRAIN')
        self.mri.refresh_from_db()
        self.assertEqual((self.mri.price, self.mri.duration_minutes, self.mri.prep_instructions,
                          self.mri.slots, self.mri.days, self.mri.modality), before)
        self.assertEqual(Scan.objects.filter(center=self.centre, name__iexact='mri brain').count(), 1)

    def test_a_name_repeated_in_the_request_is_created_once(self):
        res = self.post_import(self.client_, self.centre, [
            self.row('Twice', price=100), self.row(' twice ', price=200)])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()['created'], 1)
        self.assertEqual(len(res.json()['skipped']), 1)
        self.assertEqual(Scan.objects.get(center=self.centre, name='Twice').price, 100)

    def test_a_huge_digit_run_is_a_400_not_a_500(self):
        for field in ('price', 'duration_minutes'):
            with self.subTest(field=field):
                res = self.post_import(self.client_, self.centre, [self.row(**{field: '9' * 5000})])
                self.assertEqual(res.status_code, 400, res.content[:200])
                self.assertEqual(self.count(), 2)

    def test_a_nul_character_is_dropped_not_a_400_after_a_clean_preview(self):
        res = self.post_import(self.client_, self.centre, [self.row('N\x00ul Test')])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertTrue(Scan.objects.filter(center=self.centre, name='Nul Test').exists())

    def test_a_failure_while_creating_rolls_every_row_back(self):
        """Validation runs first, so this is the only test that reaches the create
        loop failing half way: without the transaction row A would stay."""
        real_save, calls = ScanSerializer.save, []

        def flaky(serializer, **kw):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError('boom')
            return real_save(serializer, **kw)

        self.client_.raise_request_exception = False
        with mock.patch.object(ScanSerializer, 'save', flaky):
            res = self.post_import(self.client_, self.centre,
                                   [self.row('A'), self.row('B'), self.row('C')])
        self.assertEqual(res.status_code, 500)
        self.assertEqual(self.count(), 2)

    def test_the_import_locks_the_centre_row(self):
        """SQLite ignores FOR UPDATE, so behaviour cannot show the lock; this only
        proves it is still asked for. Real concurrency needs a Postgres run."""
        real = QuerySet.select_for_update
        with mock.patch.object(QuerySet, 'select_for_update', autospec=True,
                               side_effect=real) as locked:
            res = self.post_import(self.client_, self.centre, [self.row('Locked')])
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn(Hospital, [c.args[0].model for c in locked.call_args_list])

    def test_posting_the_same_payload_twice_creates_the_rows_once(self):
        rows = [self.row('One'), self.row('Two'), self.row('Three')]
        first = self.post_import(self.client_, self.centre, rows)
        after_first = self.count()
        second = self.post_import(self.client_, self.centre, rows)
        self.assertEqual((first.status_code, first.json()['created']), (201, 3))
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()['created'], 0)
        self.assertEqual(second.json()['scans'], [])
        self.assertEqual([s['name'] for s in second.json()['skipped']], ['One', 'Two', 'Three'])
        self.assertEqual(self.count(), after_first)
        self.assertEqual(after_first, 2 + 3)
