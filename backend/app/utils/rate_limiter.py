import time
from collections import defaultdict
from functools import wraps
from flask import jsonify, request


class SlidingWindowRateLimiter:
    def __init__(self):
        self._hits = defaultdict(list)

    def is_allowed(self, key: str, max_requests: int, window_seconds: int = 60) -> bool:
        now = time.time()
        cutoff = now - window_seconds
        self._hits[key] = [t for t in self._hits[key] if t > cutoff]
        if len(self._hits[key]) >= max_requests:
            return False
        self._hits[key].append(now)
        return True


rate_limiter = SlidingWindowRateLimiter()


def rate_limit(max_per_minute: int = 30):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = f"{request.remote_addr}:{request.endpoint}"
            if not rate_limiter.is_allowed(key, max_per_minute, 60):
                return jsonify({
                    "error": "Rate limit exceeded. Please wait a moment before retrying.",
                    "code": "RATE_LIMITED",
                }), 429
            return fn(*args, **kwargs)
        return wrapper
    return decorator
