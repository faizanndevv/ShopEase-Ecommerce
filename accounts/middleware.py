
import time
from django.utils.module_loading import import_string


MIDDLEWARE_CLASSES = [
    'django.middleware.security.SecurityMiddleware',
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

        # Instrument individual middleware hooks.
        for path in MIDDLEWARE_CLASSES:
            cls = import_string(path)

            for method_name in (
                'process_request',
                'process_view',
                'process_response',
                'process_exception',
            ):
                original = getattr(cls, method_name, None)

                if original is None:
                    continue

                if getattr(original, '_timing_wrapped', False):
                    continue

                def make_wrapper(method, name, hook):
                    def wrapper(instance, request, *args, **kwargs):
                        if not request.path.startswith(
                            '/accounts/update-cart-quantity/'
                        ):
                            return method(instance, request, *args, **kwargs)

                        start = time.perf_counter()

                        try:
                            return method(
                                instance, request, *args, **kwargs
                            )
                        finally:
                            elapsed = (
                                time.perf_counter() - start
                            ) * 1000

                            print(
                                f'[MIDDLEWARE HOOK] {name} '
                                f'{hook}: {elapsed:.2f} ms',
                                flush=True
                            )

                    wrapper._timing_wrapped = True
                    return wrapper

                setattr(
                    cls,
                    method_name,
                    make_wrapper(original, path, method_name)
                )

    def __call__(self, request):
        return self.get_response(request)
