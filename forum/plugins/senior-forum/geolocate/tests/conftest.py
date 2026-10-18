import itertools

import pytest
from django.test import Client

from .places import NASHVILLE_TN


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    """Never touch the real Redis cache, which is shared with the dev site."""
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    from django.core.cache import cache

    cache.clear()


@pytest.fixture(autouse=True)
def no_network(mocker):
    """A test that forgets to mock the geocoder fails instead of calling Nominatim."""
    mocker.patch(
        "geolocate.geocoding.requests.get",
        side_effect=AssertionError("tests must not call the network"),
    )


@pytest.fixture
def mock_forward(mocker):
    return mocker.patch("geolocate.geocoding.forward", return_value=[NASHVILLE_TN])


# --- users (helpers from misago.users.test) -------------------------------------
@pytest.fixture
def user_factory(db):
    from misago.users.test import create_test_user

    numbers = itertools.count(1)

    def create(username=None):
        name = username or f"Tester{next(numbers)}"
        return create_test_user(name, f"{name.lower()}@example.com")

    return create


@pytest.fixture
def user(user_factory):
    return user_factory("Tester")


@pytest.fixture
def other_user(user_factory):
    return user_factory("Other")


@pytest.fixture
def admin(db):
    from misago.users.test import create_test_superuser

    return create_test_superuser("Admin", "admin@example.com")


# --- clients (force_login is what Misago's own login_user does) ----------------
@pytest.fixture
def guest_client():
    return Client()


def _logged_in(user):
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def user_client(user):
    return _logged_in(user)


@pytest.fixture
def other_client(other_user):
    return _logged_in(other_user)


@pytest.fixture
def admin_client(admin):
    return _logged_in(admin)


# --- categories and threads (helpers from misago.threads.test) -----------------
@pytest.fixture
def category(db):
    from misago.categories.models import Category

    return Category.objects.get(slug="first-category")  # the category Misago's own tests use


@pytest.fixture
def private_threads_category(db):
    from misago.categories.models import Category

    return Category.objects.private_threads()


@pytest.fixture
def thread_factory(category):
    from misago.threads.test import post_thread

    def create(poster, title="Test thread", category=category, **flags):
        # flags: is_hidden=True, is_unapproved=True, is_closed=True, is_pinned=True ...
        return post_thread(category, title=title, poster=poster, **flags)

    return create


@pytest.fixture
def user_thread(user, thread_factory):
    return thread_factory(user)


@pytest.fixture
def locate(db):
    """Gives a thread a saved location, in both the table and the plugin_data copy."""
    from geolocate.models import ThreadLocation

    def apply(thread, place):
        ThreadLocation.objects.create(
            thread=thread, city=place["city"], region=place["region"],
            lat=place["lat"], lon=place["lon"],
        )
        thread.plugin_data = {
            "senior_forum": {"city": place["city"], "region": place["region"]}
        }
        thread.save(update_fields=["plugin_data"])
        return thread

    return apply
