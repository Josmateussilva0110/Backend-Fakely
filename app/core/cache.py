import hashlib
from collections.abc import Callable
from concurrent.futures import Future
from threading import Lock

from cachetools import TTLCache


class ThreadSafeTTLCache:
    """TTLCache com lock, pois rotas síncronas rodam em várias threads."""

    def __init__(self, max_entries: int, ttl_seconds: int):
        self._cache: TTLCache = TTLCache(maxsize=max_entries, ttl=ttl_seconds)
        self._lock = Lock()

    def get(self, key: str):
        with self._lock:
            return self._cache.get(key)

    def set(self, key: str, value) -> None:
        with self._lock:
            self._cache[key] = value

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()


class SingleFlight[T]:
    """Junta chamadas iguais em andamento: só a primeira calcula, as outras esperam o mesmo resultado.

    Na apresentação, várias pessoas enviam o mesmo exemplo no mesmo segundo, antes de o cache ter a resposta.
    """

    def __init__(self) -> None:
        self._calls: dict[str, Future[T]] = {}
        self._lock = Lock()

    def run(self, key: str, compute: Callable[[], T], wait_timeout: float | None = None) -> T:
        with self._lock:
            future = self._calls.get(key)
            leader = future is None
            if future is None:
                future = Future()
                self._calls[key] = future
        if not leader:
            # Se a primeira falhar, as que esperavam recebem a mesma exceção. Passado o prazo, quem espera
            # desiste (TimeoutError) e a primeira continua, preenchendo o cache para os próximos
            return future.result(timeout=wait_timeout)
        try:
            result = compute()
        except BaseException as exc:
            future.set_exception(exc)
            raise
        else:
            future.set_result(result)
            return result
        finally:
            with self._lock:
                del self._calls[key]


def build_cache_key(*parts: str | None) -> str:
    raw = "\x1f".join(part or "" for part in parts)
    return hashlib.sha256(raw.encode()).hexdigest()
