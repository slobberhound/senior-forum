import json

import pytest
from django.urls import reverse

from geolocate import geocoding, views
from geolocate.models import ThreadLocation
from misago.threads.models import Thread

from .places import BIRMINGHAM, NASHVILLE_GA, NASHVILLE_TN, TUSCALOOSA

pytestmark = pytest.mark.django_db


def location_url(thread):
    return reverse("senior-thread-location", kwargs={"pk": thread.pk})


def post_json(client, url, payload):
    return client.post(url, json.dumps(payload), content_type="application/json")


# --- save / remove endpoint ----------------------------------------------------
def test_thread_location_saves_location_for_thread_starter(
    user_client, user_thread, mock_forward
):
    response = post_json(
        user_client, location_url(user_thread), {"city": "Nashville", "region": "Tennessee"}
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True, "city": "Nashville", "region": "Tennessee"}
    location = ThreadLocation.objects.get(thread=user_thread)
    assert (location.city, location.region) == ("Nashville", "Tennessee")
    mock_forward.assert_called_once_with("Nashville, Tennessee")


def test_thread_location_keeps_display_copy_in_plugin_data(
    user_client, user_thread, mock_forward
):
    post_json(user_client, location_url(user_thread), {"city": "Nashville", "region": "Tennessee"})

    user_thread.refresh_from_db()
    assert user_thread.plugin_data["senior_forum"] == {
        "city": "Nashville", "region": "Tennessee",
    }


def test_thread_location_stores_the_city_center_not_client_supplied_coordinates(
    user_client, user_thread, mock_forward
):
    post_json(user_client, location_url(user_thread), {"city": "Nashville", "lat": 1.0, "lon": 2.0})

    location = ThreadLocation.objects.get(thread=user_thread)
    assert (location.lat, location.lon) == (NASHVILLE_TN["lat"], NASHVILLE_TN["lon"])


def test_thread_location_rejects_raw_coordinates(user_client, user_thread, mock_forward):
    response = post_json(user_client, location_url(user_thread), {"lat": 36.1, "lon": -86.7})

    assert response.status_code == 400
    assert not ThreadLocation.objects.exists()
    mock_forward.assert_not_called()


def test_thread_location_retries_with_city_alone_when_city_and_region_find_nothing(
    user_client, user_thread, mock_forward
):
    mock_forward.side_effect = [[], [NASHVILLE_TN]]

    response = post_json(
        user_client, location_url(user_thread), {"city": "Nashville", "region": "Tenn"}
    )

    assert response.status_code == 200
    assert [call.args[0] for call in mock_forward.call_args_list] == [
        "Nashville, Tenn", "Nashville",
    ]


def test_thread_location_replaces_existing_location(user_client, user_thread, mock_forward):
    post_json(user_client, location_url(user_thread), {"city": "Nashville"})
    mock_forward.return_value = [TUSCALOOSA]
    post_json(user_client, location_url(user_thread), {"city": "Tuscaloosa"})

    assert ThreadLocation.objects.filter(thread=user_thread).count() == 1
    assert ThreadLocation.objects.get(thread=user_thread).city == "Tuscaloosa"


def test_thread_location_returns_404_for_unknown_place(user_client, user_thread, mock_forward):
    mock_forward.return_value = []

    response = post_json(user_client, location_url(user_thread), {"city": "zzzzqqxx"})

    assert response.status_code == 404
    assert not ThreadLocation.objects.exists()


def test_thread_location_returns_502_when_geocoder_is_down(user_client, user_thread, mock_forward):
    mock_forward.side_effect = geocoding.GeocodingError("down")

    response = post_json(user_client, location_url(user_thread), {"city": "Nashville"})

    assert response.status_code == 502


@pytest.mark.parametrize("payload", [{}, {"city": ""}, {"city": "   "}])
def test_thread_location_returns_400_without_a_city(user_client, user_thread, payload):
    assert post_json(user_client, location_url(user_thread), payload).status_code == 400


def test_thread_location_returns_400_for_invalid_json(user_client, user_thread):
    response = user_client.post(location_url(user_thread), "not json", content_type="application/json")

    assert response.status_code == 400


def test_thread_location_rejects_guests(guest_client, user_thread, mock_forward):
    response = post_json(guest_client, location_url(user_thread), {"city": "Nashville"})

    assert response.status_code == 403
    assert not ThreadLocation.objects.exists()


def test_thread_location_rejects_users_who_did_not_start_the_thread(
    other_client, user_thread, mock_forward
):
    response = post_json(other_client, location_url(user_thread), {"city": "Nashville"})

    assert response.status_code == 403
    assert not ThreadLocation.objects.exists()


def test_thread_location_allows_superusers_on_any_thread(admin_client, user_thread, mock_forward):
    response = post_json(admin_client, location_url(user_thread), {"city": "Nashville"})

    assert response.status_code == 200


def test_thread_location_rejects_private_threads(
    user, user_client, thread_factory, private_threads_category, mock_forward
):
    thread = thread_factory(user, category=private_threads_category)

    response = post_json(user_client, location_url(thread), {"city": "Nashville"})

    assert response.status_code == 400
    assert not ThreadLocation.objects.exists()


def test_thread_location_returns_404_for_unknown_thread(user_client):
    assert user_client.delete(reverse("senior-thread-location", kwargs={"pk": 999999})).status_code == 404


def test_thread_location_does_not_allow_get(user_client, user_thread):
    assert user_client.get(location_url(user_thread)).status_code == 405


def test_thread_location_delete_removes_both_copies(user_client, user_thread, locate):
    locate(user_thread, NASHVILLE_TN)

    response = user_client.delete(location_url(user_thread))

    assert response.status_code == 200
    assert not ThreadLocation.objects.filter(thread=user_thread).exists()
    user_thread.refresh_from_db()
    assert "senior_forum" not in user_thread.plugin_data


def test_thread_location_delete_succeeds_when_there_is_nothing_to_remove(user_client, user_thread):
    assert user_client.delete(location_url(user_thread)).status_code == 200


# --- batch endpoint used by thread lists -------------------------------------------
def locations_for(client, *thread_ids):
    response = client.get(reverse("senior-locations"), {"threads": ",".join(map(str, thread_ids))})
    assert response.status_code == 200
    return response.json()["locations"]


def test_locations_returns_city_and_region_for_visible_threads(user_client, user_thread, locate):
    locate(user_thread, NASHVILLE_TN)

    assert locations_for(user_client, user_thread.pk) == {
        str(user_thread.pk): {"city": "Nashville", "region": "Tennessee"}
    }


def test_locations_omits_threads_without_a_location(user_client, user_thread):
    assert locations_for(user_client, user_thread.pk) == {}


def test_locations_ignores_junk_ids(user_client):
    response = user_client.get(reverse("senior-locations"), {"threads": "abc,,-1,1; drop table"})

    assert response.json() == {"locations": {}}


def test_locations_are_visible_to_guests_for_public_threads(guest_client, user_thread, locate):
    locate(user_thread, NASHVILLE_TN)

    assert str(user_thread.pk) in locations_for(guest_client, user_thread.pk)


def test_locations_hide_private_threads(
    user, user_client, thread_factory, private_threads_category, locate
):
    thread = locate(thread_factory(user, category=private_threads_category), NASHVILLE_TN)

    assert locations_for(user_client, thread.pk) == {}


def test_locations_hide_hidden_threads_from_guests(guest_client, user, thread_factory, locate):
    thread = locate(thread_factory(user, is_hidden=True), NASHVILLE_TN)

    assert locations_for(guest_client, thread.pk) == {}


def test_locations_hide_unapproved_threads_from_guests(guest_client, user, thread_factory, locate):
    thread = locate(thread_factory(user, is_unapproved=True), NASHVILLE_TN)

    assert locations_for(guest_client, thread.pk) == {}


def test_locations_response_is_not_cacheable(user_client):
    response = user_client.get(reverse("senior-locations"), {"threads": "1"})

    assert "no-store" in response["Cache-Control"]


# --- distance and radius -------------------------------------------------------
def test_miles_between_matches_a_known_distance():
    distance = views._miles_between(
        TUSCALOOSA["lat"], TUSCALOOSA["lon"], BIRMINGHAM["lat"], BIRMINGHAM["lon"]
    )

    assert distance == pytest.approx(55, abs=3)


def test_miles_between_is_zero_for_the_same_point_and_symmetric():
    a, b = TUSCALOOSA, NASHVILLE_TN

    assert views._miles_between(a["lat"], a["lon"], a["lat"], a["lon"]) == pytest.approx(0)
    assert views._miles_between(a["lat"], a["lon"], b["lat"], b["lon"]) == pytest.approx(
        views._miles_between(b["lat"], b["lon"], a["lat"], a["lon"])
    )


@pytest.fixture
def all_threads_visible(mocker):
    """Isolates the radius math from permissions, which are tested separately."""
    return mocker.patch(
        "geolocate.views._visible_threads", side_effect=lambda request: Thread.objects.all()
    )


@pytest.fixture
def three_cities(user, thread_factory, locate):
    for place in (TUSCALOOSA, BIRMINGHAM, NASHVILLE_TN):
        locate(thread_factory(user, title=place["city"]), place)


def test_search_returns_only_threads_inside_the_radius(three_cities, all_threads_visible):
    titles = [r["thread"].title for r in views._search(None, TUSCALOOSA, 25)]

    assert titles == ["Tuscaloosa"]


def test_search_lists_nearest_threads_first(three_cities, all_threads_visible):
    results = views._search(None, TUSCALOOSA, 100)

    assert [r["thread"].title for r in results] == ["Tuscaloosa", "Birmingham"]
    assert results[0]["miles"] == 0
    assert results[1]["miles"] == pytest.approx(55, abs=3)


# --- results page --------------------------------------------------------------
def results_url():
    return reverse("senior-results")


def test_results_redirect_to_the_form_without_a_city(user_client):
    response = user_client.get(results_url())

    assert response.status_code == 302
    assert response.url == reverse("senior-search")


def test_results_ask_which_place_when_the_name_is_ambiguous(user_client, mock_forward):
    mock_forward.return_value = [NASHVILLE_TN, NASHVILLE_GA]

    response = user_client.get(results_url(), {"city": "Nashville"})

    assert response.status_code == 200
    assert len(response.context["candidates"]) == 2
    assert response.context["center"] is None


def test_results_use_the_region_to_pick_between_places(user_client, mock_forward):
    mock_forward.return_value = [NASHVILLE_GA, NASHVILLE_TN]

    response = user_client.get(results_url(), {"city": "Nashville", "region": "Tennessee"})

    assert response.context["candidates"] == []
    assert response.context["center"]["region"] == "Tennessee"


def test_results_use_picked_coordinates_without_geocoding(user_client, mock_forward):
    response = user_client.get(
        results_url(), {"city": "Nashville", "region": "Georgia", "lat": 31.2, "lon": -83.25}
    )

    assert response.context["center"]["lat"] == 31.2
    mock_forward.assert_not_called()


def test_results_ignore_out_of_range_coordinates(user_client, mock_forward):
    user_client.get(results_url(), {"city": "Nashville", "lat": 999, "lon": 0})

    mock_forward.assert_called_once()


def test_results_report_an_unknown_place(user_client, mock_forward):
    mock_forward.return_value = []

    response = user_client.get(results_url(), {"city": "zzzzqqxx"})

    assert response.context["error"]
    assert response.context["center"] is None


def test_results_report_a_geocoder_outage(user_client, mock_forward):
    mock_forward.side_effect = geocoding.GeocodingError("down")

    response = user_client.get(results_url(), {"city": "Nashville"})

    assert "unavailable" in response.context["error"]


def test_results_fall_back_to_a_default_radius_for_unsupported_values(user_client, mock_forward):
    response = user_client.get(results_url(), {"city": "Nashville", "radius": 7})

    assert response.context["radius"] == 25


def test_results_list_nearby_threads_for_guests(guest_client, user_thread, locate, mock_forward):
    locate(user_thread, TUSCALOOSA)
    mock_forward.return_value = [TUSCALOOSA]

    response = guest_client.get(results_url(), {"city": "Tuscaloosa", "region": "Alabama"})

    assert [r["thread"] for r in response.context["page"].object_list] == [user_thread]


def test_results_are_paginated(user, user_client, thread_factory, locate, mock_forward, mocker):
    mocker.patch("geolocate.views.PER_PAGE", 2)
    mock_forward.return_value = [TUSCALOOSA]
    for number in range(3):
        locate(thread_factory(user, title=f"Thread {number}"), TUSCALOOSA)
    query = {"city": "Tuscaloosa", "region": "Alabama"}

    first = user_client.get(results_url(), query)
    second = user_client.get(results_url(), {**query, "page": 2})

    assert len(first.context["page"].object_list) == 2
    assert len(second.context["page"].object_list) == 1
    assert first.context["total"] == 3
