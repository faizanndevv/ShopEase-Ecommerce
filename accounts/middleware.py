
import time


class RequestTimingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        start_time = time.perf_counter()

        response = self.get_response(request)

        total_time = time.perf_counter() - start_time

        if request.path.startswith('/accounts/update-cart-quantity/'):
            print(
                f"\n========== COMPLETE REQUEST TIME =========="
                f"\nPath: {request.path}"
                f"\nTotal Django request: {total_time * 1000:.2f} ms"
                f"\nHTTP Status: {response.status_code}"
                f"\n============================================",
                flush=True
            )

        return response
