import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.cache import SingleFlight


def test_failure_reaches_every_waiting_call_and_key_is_released():
    flight: SingleFlight[int] = SingleFlight()
    started, release = threading.Event(), threading.Event()

    def failing() -> int:
        started.set()
        release.wait(timeout=5)
        raise RuntimeError("fora do ar")

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(flight.run, "k", failing)
        assert started.wait(timeout=5)
        second = pool.submit(flight.run, "k", lambda: 1)
        # Dá tempo de a segunda chamada entrar na espera antes de a primeira falhar
        time.sleep(0.1)
        release.set()
        for future in (first, second):
            with pytest.raises(RuntimeError):
                future.result(timeout=5)
    # Depois da falha, a próxima chamada calcula de novo
    assert flight.run("k", lambda: 2) == 2
