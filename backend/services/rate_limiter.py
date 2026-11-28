"""A small in-memory rate limiter for routes that have no database row to count
(Sprint 7, #59).

Public fire reports are limited in the database (services/report_store.py).
Two other routes had no limit at all:

* ``POST /api/ash-detective`` calls a paid model API with the operator's key.
* The staff routes make one outbound call to Supabase Auth per request, so a
  stream of bad tokens would be forwarded to Supabase.

``SlidingWindowLimiter`` keeps the timestamps of each sender's recent requests
in memory. Known limits, also listed in docs/security-privacy-hardening.md:

* State is per process. With ``--workers 2`` a sender can get up to twice the
  limit, and a restart clears the counts.
* The sender key is the IP address (see services/client_ip.py), so people
  behind one shared address share a limit.

That is enough to stop accidental loops and casual abuse. It is not a
replacement for rate limiting at the platform edge.
"""

import math
import threading
import time
from collections import deque

# Never remember more than this many senders, so a flood of different keys
# cannot grow memory without bound. The oldest senders are dropped first.
MAX_TRACKED_KEYS = 10_000


class SlidingWindowLimiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._hits = {}
        self._lock = threading.Lock()

    def check(self, key, limit, window_seconds):
        """Record one request from ``key``.

        Returns ``(True, 0)`` if it is allowed, or ``(False, retry_after)``
        with the whole seconds until the oldest counted request leaves the
        window. A refused request is not counted, so waiting is enough.
        """
        now = self._clock()
        cutoff = now - window_seconds
        with self._lock:
            hits = self._hits.get(key)
            if hits is None:
                hits = deque()
                self._hits[key] = hits
                if len(self._hits) > MAX_TRACKED_KEYS:
                    self._drop_oldest()
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                retry_after = math.ceil(hits[0] + window_seconds - now)
                return False, max(retry_after, 1)
            hits.append(now)
            return True, 0

    def _drop_oldest(self):
        # dicts keep insertion order, so the first key is the oldest sender.
        oldest = next(iter(self._hits))
        del self._hits[oldest]

    def reset(self):
        with self._lock:
            self._hits.clear()
