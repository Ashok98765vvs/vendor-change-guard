import functools
import time


def retry(attempts: int = 3, base_delay: float = 0.2, exceptions=(Exception,), sleep=time.sleep):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            for i in range(attempts):
                try:
                    return fn(*a, **kw)
                except exceptions:
                    if i == attempts - 1:
                        raise
                    sleep(base_delay * (2 ** i))
        return wrapper
    return deco
