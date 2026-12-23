import functools


def count_calls(fn):
    # TODO: увеличь wrapper.calls на каждом вызове и верни результат fn
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    wrapper.calls = 0
    return wrapper
