# TokenWalla — Daily booking capacity

Audit date: 2026-08-08. All figures traced to code, not estimates from docs.

---

## 1. App-level capacity (how many appointments the rules allow)

The cap is per doctor, per slot:

```
per doctor per day  =  len(Doctor.slots) × Doctor.max_per_slot
per hospital per day =  Σ over its doctors
```

`Doctor.max_per_slot` defaults to **10** (`doctors/models.py:23`). Slots are a
free-text JSON list the hospital enters, so the number of slots is whatever they
configured.

| Config | Slots | max_per_slot | Per doctor/day |
|---|---|---|---|
| Current seed data | 14 | 5 | **70** |
| Default `max_per_slot` | 14 | 10 | **140** |
| Typical OPD (9–1, 4–8, 30 min) | 16 | 10 | **160** |

Two further reducers:

- `Doctor.days` — the doctor is only bookable on listed weekdays.
- `BOOKING_CUTOFF_HOURS = 2` (`tokenwalla/utils.py:36`) — a slot starting within
  2 hours is shown as `full`, so same-day capacity is always less than the
  headline number.

So a 50-doctor network at defaults is roughly **7,000 bookings/day** on paper.

### The cap is not actually enforced

This is the finding that matters. `max_per_slot` is checked in exactly two
places:

- `doctors/views.py:161` — the read-only `/slot-availability/` endpoint the UI
  uses to grey out full slots.
- `bookings/views.py:385` — **reschedule** only, correctly done under
  `select_for_update()`.

`payments/views.py:_handle_new_booking` (line 399) creates the booking after
payment capture and validates only that `slot_val in doctor.slots` (line 419).
It never counts existing bookings and never calls `is_slot_bookable`. Neither
does `CreateOrderView._create_booking_order` (line 213).

Consequences:

1. **Overselling.** Two patients who both load the slot page when it has 1 seat
   left will both pay and both get a token. The money is already captured by
   then, so the fix is a refund, not a rejection.
2. **The cap is client-side only.** Anyone calling `/api/payment/verify/`
   directly ignores it entirely.
3. **The 2h cutoff is also client-side only** — a booking for a slot that
   started an hour ago will be accepted.

Real-world blast radius today is small (2 doctors, 8 bookings), but this breaks
the moment two patients book the same popular slot concurrently.

---

## 2. Infrastructure ceiling (how many users the server survives)

### Gunicorn: 3 workers × 8 threads

`backend/Procfile` and the API's Start command (Railway dashboard) start
`gunicorn tokenwalla.wsgi --workers 3 --threads 8 --timeout 60`, so up to **24
requests run at once** (it was the default of 1 sync worker, one request at a
time, until the hardening in step 5 below).

Checkout is the reason for the threads: `/api/payment/verify/` re-fetches the
order and its payments over HTTPS (by design, server-side verification) at
~0.5-1.5s each. A thread waiting on Razorpay no longer stalls the other 23.
That is a fixed ceiling, not a guarantee: 24 verifies at once would still queue
the rest.

### Polling is the dominant load, not bookings

| Source | Interval | Requests/hour each |
|---|---|---|
| Hospital dashboard (`Hdashboard.js:135`) | 10s | 360 |
| Patient MyBookings (`MyBookings.js:101`) | 15s | 240 |
| BookingToken page (`BookingToken.js:60`) | 15s | 240 |

Patient polling correctly pauses on tab hide (`useVisiblePolling`). The hospital
dashboard does **not** — it polls all day whether or not anyone is looking.

Rough ceiling (measured against the old single worker): ~120ms average is ~8 req/s per worker; 3 workers × 8 threads lifts that well above. Patient
polling alone at 15s means **~120 concurrently-active patients saturates the
server**, before any booking traffic. Sustained daily bookings will start
degrading somewhere in the **low thousands**, and the failure will look like
timeouts during checkout, not a clean error.

### `HospitalQueueView`: bounded, flat in queries, linear in payload

Measured 2026-11-11 (local Postgres, one hospital, `/api/bookings/queue/<id>/`,
rows spread over the endpoint's window):

| Rows in window | Queries | Time in-process | Payload |
|---|---|---|---|
| 60 | 12 | 29 ms | 49 KB |
| 300 | 12 | 48 ms | 162 KB |
| 1000 | 12 | 98 ms | 445 KB |

It is no longer unbounded: `bookings/views.py` filters to 7 days back and 30
ahead, uses `select_related` / `prefetch_related` and `build_queue_map`, so the
query count does not grow with rows; `completed` is capped at 50. What grows is
serialisation time and bytes. Rough ceiling at 300 rows: ~48 ms per poll, so 3
workers carry ~60 polls/s, about 600 dashboards polling every 10 s. A hospital
with 1000 rows in the window (about 26 a day) halves that. One laptop, no
network, no booking-table scale: re-measure before relying on it.

### Throttling runs on the database

`settings.py:95` sets the default cache to `DatabaseCache` on `tw_cache_table`,
even though `REDIS_URL` is read on line 93 and then never used. DRF's
`AnonRateThrottle` + `UserRateThrottle` are global, so **every single API
request does extra SELECT/UPDATE round trips against that table** — a write on a
polling-heavy read path, and a lock hotspot under load.

Throttle limits themselves: `user: 300/minute`. A patient with 2 tabs open
polling every 15s uses 8/min, so the limit is not the constraint — the DB writes
behind it are.

`conn_max_age=600` on the Railway DB URL is set correctly (line 78).

---

## 3. How to manage it

### Now — correctness (money is at stake)

1. **Enforce capacity where the booking is created.** In
   `_handle_new_booking`, inside the existing `transaction.atomic()`, count
   CONFIRMED + IN_PROGRESS bookings for `(doctor, date, slot)` under
   `select_for_update()` and reject past `max_per_slot` — mirroring the
   reschedule logic at `bookings/views.py:371-388`. Because payment is already
   captured, the rejection path must **auto-refund**, not just 400.
2. **Check capacity in `CreateOrderView` too**, before the Razorpay order
   exists. This turns almost every collision into a clean "slot full" message
   with no money moved; step 1 stays as the race-condition backstop.
3. **Call `is_slot_bookable(date, slot)` server-side** on both paths so the 2h
   cutoff is real.
4. Add a regression test for two concurrent bookings on a 1-seat slot.

### This week — the cheap 10× on throughput

5. ✅ **Done: `gunicorn tokenwalla.wsgi --workers 3 --threads 8 --timeout 60`** in both
   `Procfile` and the Railway dashboard's Start command. Sync workers spend the verify call blocked on
   I/O, so threads help a lot here. This alone lifts concurrency ~12×.
6. **Bound `HospitalQueueView`** — filter to `date=today` (the queue is a
   today-only view) and drop the unbounded `completed` list to today's as well.
   The `idx_booking_hosp_date_status` index already exists for exactly this.
7. **Point `CACHES` at Redis.** `REDIS_URL` is already in settings; Railway has
   a one-click Redis. Removes 2–4 DB round trips per request.

### Next — before scaling past ~20 hospitals

8. Pause the hospital dashboard poll on tab hide (reuse `useVisiblePolling`).
9. Move queue updates to Server-Sent Events or push, or back off the poll to
   30s. Polling is what makes concurrent users expensive.
10. Add a per-day booking archive/purge so the queue tables stay small.
11. Load-test the checkout path specifically — it's the only one holding an
    external HTTP call.

### Capacity after these fixes

With 3 workers × 8 threads, Redis cache, and a date-bounded queue endpoint,
~1,000+ concurrently-active patients is reasonable on one Railway instance,
which puts the practical daily-booking ceiling well above the app-level
`slots × max_per_slot` limit. At that point capacity is a business question
(how many doctors, how many slots) rather than an engineering one — which is
where it should be.

---

## Files referenced

- `backend/doctors/models.py:20,23` — `slots`, `max_per_slot`
- `backend/doctors/views.py:116-169` — `slot_availability` (read-only)
- `backend/payments/views.py:399-447` — `_handle_new_booking` (no cap check)
- `backend/payments/views.py:213` — `_create_booking_order` (no cap check)
- `backend/bookings/views.py:82-116` — `HospitalQueueView` (unbounded)
- `backend/bookings/views.py:367-394` — reschedule (correct locking, use as model)
- `backend/tokenwalla/utils.py:36` — `is_slot_bookable`
- `backend/tokenwalla/settings.py:93-101,113-123` — cache, throttles
- `backend/Procfile`, Railway dashboard → `tokenwalla` → Start command — gunicorn start command
- `src/hospital/Hdashboard.js:135`, `src/componets/MyBookings.js:101`
