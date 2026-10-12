"""
backend/tokenwalla/pagination.py

Shared pagination classes.

These lived in `bookings/views.py` and were used only there. They moved here
when the doctor and scan browse lists needed the same behaviour: a class used
by three apps does not belong inside one of them.

Why `OptionalPagination` is the default for a browse list
--------------------------------------------------------
`REST_FRAMEWORK['DEFAULT_PAGINATION_CLASS']` is `PageNumberPagination` with
`PAGE_SIZE = 50`, so every ModelViewSet list silently returned at most 50 rows.
Neither the website nor the mobile app reads `next` — both unwrap `results` and
stop — so row 51 onward simply did not exist to a patient, with no error
anywhere. 22 doctors today made it invisible rather than absent.

`OptionalPagination` answers with the full list unless the caller asks for a
page, which is the same contract `MyBookingsView` has always had. The
`?page=`/`?page_size=` door stays open for whenever a list does get long
enough to need it.
"""
from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    page_size             = 50
    page_size_query_param = 'page_size'
    max_page_size         = 200


class OptionalPagination(StandardPagination):
    """Same page sizing as StandardPagination, but off unless the caller asks.

    The bare-array response is a live contract with the website and the mobile
    app (a separate repo, released on its own schedule) — neither sends a `page`
    param today, so this must stay opt-in rather than always-on like
    AllBookingsView's pagination.
    """

    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param not in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view)
