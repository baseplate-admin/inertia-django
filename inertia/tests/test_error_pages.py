from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import path

from inertia import render


def handler404(request, exception):
    return render(request, "Error", {"status": 404}, status=404)


def unavailable(request):
    return render(
        request,
        "Error",
        {"status": 503},
        status=503,
        headers={"Retry-After": "60"},
    )


urlpatterns = [path("unavailable/", unavailable)]


@override_settings(DEBUG=False, ROOT_URLCONF=__name__)
class ErrorPagesTestCase(SimpleTestCase):
    def test_django_not_found_handler_preserves_the_status_on_first_load(self):
        response = self.client.get("/missing/")

        self.assertContains(response, '"component": "Error"', status_code=404)

    def test_django_not_found_handler_returns_an_inertia_page(self):
        response = self.client.get("/missing/", headers={"X-Inertia": "true"})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.headers["X-Inertia"], "true")
        self.assertEqual(response.json()["props"], {"status": 404})

    def test_error_page_can_supply_headers_without_a_session(self):
        request = RequestFactory().get("/unavailable/")
        response = unavailable(request)

        self.assertContains(response, '"component": "Error"', status_code=503)
        self.assertEqual(response.headers["Retry-After"], "60")
