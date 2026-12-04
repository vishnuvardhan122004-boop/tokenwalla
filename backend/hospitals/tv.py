"""The hospital TV screen (ROADMAP 104, slice 1).

One screen per hospital opens from a secret link, /tv/<key>, with no login. It
shows numbers only: who is being seen and the next few waiting, per doctor.
Never a patient's name, mobile, age or booking id: the screen hangs on a wall.
"""
import secrets

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from bookings.models import Booking
from bookings.utils import queue_sort_key, tv_number
from .models import Hospital

TV_NEXT = 5   # waiting numbers shown per doctor


class TvScreenThrottle(AnonRateThrottle):
    scope = 'tv_screen'


class TvScreenView(APIView):
    """GET /api/hospitals/tv/<key>/ — public. 404 for a key that isn't live."""
    permission_classes = []
    authentication_classes = []
    throttle_classes = [TvScreenThrottle]

    def get(self, request, key):
        from bookings.views import _self_checkin_doctors, _self_checkin_hospital
        hospital = Hospital.objects.filter(tv_key=key).first() if key else None
        hospital = hospital and _self_checkin_hospital(hospital.pk)   # active, not a test fixture
        if hospital is None:
            return self._send({'message': 'This TV link is no longer active.'}, 404)

        today = timezone.localdate()
        doctors = _self_checkin_doctors(hospital, today)
        rows = (Booking.objects.filter(hospital=hospital, doctor__in=doctors, date=today,
                                       status__in=('CONFIRMED', 'IN_PROGRESS'))
                .values('doctor_id', 'token', 'day_number', 'status', 'date', 'slot', 'is_priority', 'created'))
        by_doctor = {}
        for r in sorted(rows, key=queue_sort_key):
            by_doctor.setdefault(r['doctor_id'], []).append(r)

        out = []
        for d in doctors:
            mine = by_doctor.get(d.id, [])
            calling = [r for r in mine if r['status'] == 'IN_PROGRESS']
            waiting = [r for r in mine if r['status'] == 'CONFIRMED']
            out.append({
                'name': d.name, 'specialization': d.specialization,
                'now_calling': tv_number(calling[0]['token'], calling[0]['day_number']) if calling else None,
                'next': [tv_number(r['token'], r['day_number']) for r in waiting[:TV_NEXT]],
                'waiting': len(waiting),
            })
        return self._send({
            'hospital': {'name': hospital.name, 'city': hospital.city},
            'self_checkin_open': hospital.self_checkin_open,
            'checkin_path': f'/checkin/{hospital.pk}' if hospital.self_checkin_open else '',
            'doctors': out,
        })

    @staticmethod
    def _send(body, status=200):
        r = Response(body, status=status)
        r['Cache-Control'] = 'no-store'
        return r


class HospitalTvKeyView(APIView):
    """/api/hospitals/<pk>/tv-key/ — the hospital (or an admin) manages its TV link.

    GET  → {tv_key} (null until one is made)
    POST → makes a new key. "New TV link": the old link stops working at once.
    """
    permission_classes = [IsAuthenticated]

    def _hospital(self, request, pk):
        user = request.user
        if not (user.role == 'admin' or user.is_staff
                or (user.role == 'hospital' and str(user.last_name) == str(pk))):
            return None
        return Hospital.objects.filter(pk=pk).first()

    def get(self, request, pk):
        h = self._hospital(request, pk)
        if h is None:
            return Response({'message': 'Not allowed.'}, status=403)
        return Response({'tv_key': h.tv_key})

    def post(self, request, pk):
        h = self._hospital(request, pk)
        if h is None:
            return Response({'message': 'Not allowed.'}, status=403)
        h.tv_key = secrets.token_urlsafe(18)
        h.save(update_fields=['tv_key'])
        return Response({'tv_key': h.tv_key})
