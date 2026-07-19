"""登录防爆破：内存级 IP 失败计数"""
from datetime import datetime, timedelta, timezone

from app.config import settings


class LoginRateLimiter:
    def __init__(self) -> None:
        self._failures: dict[str, list[datetime]] = {}

    def is_locked(self, ip: str) -> bool:
        self._cleanup(ip)
        return len(self._failures.get(ip, [])) >= settings.LOGIN_MAX_FAILURES

    def record_failure(self, ip: str) -> None:
        self._failures.setdefault(ip, []).append(datetime.now(timezone.utc))

    def reset(self, ip: str) -> None:
        self._failures.pop(ip, None)

    def remaining_lock_seconds(self, ip: str) -> int:
        fails = self._failures.get(ip, [])
        if len(fails) < settings.LOGIN_MAX_FAILURES:
            return 0
        oldest = fails[0]
        unlock_at = oldest + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
        return max(0, int((unlock_at - datetime.now(timezone.utc)).total_seconds()))

    def _cleanup(self, ip: str) -> None:
        fails = self._failures.get(ip, [])
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
        self._failures[ip] = [f for f in fails if f > cutoff]
        if not self._failures[ip]:
            self._failures.pop(ip, None)


login_rate_limiter = LoginRateLimiter()
