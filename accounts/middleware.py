
import time
from django.utils.module_loading import import_string


MIDDLEWARE_CLASSES = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


class RequestTimingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

        for path in MIDDLEWARE_CLASSES:
            cls = import_string(path)
            original_call = cls.__call__

            if getattr(original_call, '_timing_wrapped', False):
                continue

            def make_wrapper(original, middleware_path):

                def timed_call(instance, request, *args, **kwargs):
                    if not request.path.startswith(
                        '/accounts/update-cart-quantity/'
                    ):
                        return original(instance, request, *args, **kwargs)

                    if not hasattr(request, '_middleware_stack'):
                        request._middleware_stack = []

                    frame = {
                        'name': middleware_path,
                        'start': time.perf_counter(),
                        'child_time': 0
                    }

                    request._middleware_stack.append(frame)

                    try:
                        return original(instance, request, *args, **kwargs)
                    finally:
                        elapsed = (
                            time.perf_counter() - frame['start']
                        ) * 1000

                        exclusive = max(
                            0,
                            elapsed - frame['child_time']
                        )

                        request._middleware_stack.pop()

                        if request._middleware_stack:
                            request._middleware_stack[-1]['child_time'] += elapsed

                        print(
                            f'[MIDDLEWARE] {middleware_path}: '
                            f'{exclusive:.2f} ms exclusive',
                            flush=True
                        )

                timed_call._timing_wrapped = True
                return timed_call

            cls.__call__ = make_wrapper(original_call, path)

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)

        if request.path.startswith('/accounts/update-cart-quantity/'):
            print(
                f'[COMPLETE REQUEST] '
                f'{(time.perf_counter() - start) * 1000:.2f} ms',
                flush=True
            )

        return response
