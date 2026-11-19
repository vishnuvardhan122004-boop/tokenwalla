"""
backend/influencers/views.py — promo codes (ROADMAP 81).

Slice 1 is only the checkout side: asking "does this code work for me?" before
paying. The price itself is always rebuilt by create-order and verify, never
taken from here.
"""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from payments.fees import compute_fee_breakdown

from .utils import promo_problem


class CheckCodeView(APIView):
    """POST /api/influencers/check-code/ {code, bookedForMobile?} → 200 {valid:true}
    or 400 {code, message}. A read: it writes nothing."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        influencer, problem = promo_problem(
            request.data.get('code'), request.user,
            str(request.data.get('bookedForMobile', '') or '').strip()[:15])
        if problem:
            return Response(problem, status=400)
        # The saving is the same for every doctor (it comes off the platform fee
        # alone), so the page shows it without doing any tax math of its own.
        saving = compute_fee_breakdown(0, influencer=True)['influencer_saving']
        return Response({'valid': True, 'code': influencer.code, 'saving': str(saving),
                         'message': f'Code applied. You save ₹{saving.normalize():f}.'})
