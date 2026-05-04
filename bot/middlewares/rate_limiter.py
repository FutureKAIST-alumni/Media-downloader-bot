import time
from collections import defaultdict

# In-memory rate limit store: {(user_id, action): (count, window_start)}
_rate_store: dict = {}

async def check_rate_limit(user_id: int, action: str, max_per_hour: int) -> bool:
    """Returns True if allowed, False if rate limited. Pure in-memory — no DB hit."""
    key = (user_id, action)
    now = time.time()
    
    if key in _rate_store:
        count, window_start = _rate_store[key]
        if now - window_start < 3600:
            if count >= max_per_hour:
                return False
            _rate_store[key] = (count + 1, window_start)
        else:
            # Window expired — reset
            _rate_store[key] = (1, now)
    else:
        _rate_store[key] = (1, now)
    
    return True
