from unittest.mock import patch

from django.core.cache import caches
from django.test import SimpleTestCase, override_settings
from django.urls import path
from django.views.decorators.cache import cache_page

from inertia import render


@cache_page(60, cache="inertia_test")
def cached_page(request):
    return render(request, "Cached", {"title": page_title, "items": ["first"]})


def page_title():
    return "Example"


urlpatterns = [path("cached/", cached_page)]


@override_settings(
    ROOT_URLCONF=__name__,
    CACHES={
        "default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"},
        "inertia_test": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    },
)
class CacheVariantTests(SimpleTestCase):
    def setUp(self):
        self.addCleanup(caches["inertia_test"].clear)

    def test_cached_partial_response_is_not_reused_for_other_visits(self):
        partial = {
            "X-Inertia": "true",
            "X-Inertia-Partial-Component": "Cached",
            "X-Inertia-Partial-Data": "title",
        }
        requests = [
            (partial, {"title": "Example"}),
            ({**partial, "X-Inertia-Partial-Data": "items"}, {"items": ["first"]}),
            ({"X-Inertia": "true"}, {"title": "Example", "items": ["first"]}),
            (partial, {"title": "Example"}),
        ]

        with patch(f"{__name__}.page_title", wraps=page_title) as title:
            for headers, props in requests:
                with self.subTest(headers=headers):
                    response = self.client.get("/cached/", headers=headers)
                    self.assertEqual(response.json()["props"], props)

            self.assertContains(self.client.get("/cached/"), 'data-page="app"')
            self.assertEqual(title.call_count, 3)
