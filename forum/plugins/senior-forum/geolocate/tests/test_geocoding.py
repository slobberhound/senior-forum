import pytest
import requests

from geolocate import geocoding

NOMINATIM_NASHVILLE = {
    "lat": "36.1622767",
    "lon": "-86.7742984",
    "address": {"city": "Nashville", "state": "Tennessee"},
}


@pytest.fixture
def nominatim(mocker):
    response = mocker.Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = [NOMINATIM_NASHVILLE]
    get = mocker.patch("geolocate.geocoding.requests.get", return_value=response)
    get.response = response
    return get


def test_forward_returns_place_with_region_and_the_place_center(nominatim):
    assert geocoding.forward("Nashville") == [
        {"city": "Nashville", "region": "Tennessee", "lat": 36.1622767, "lon": -86.7742984}
    ]


def test_forward_falls_back_to_town_or_village_names(nominatim):
    nominatim.response.json.return_value = [
        {"lat": "1", "lon": "2", "address": {"village": "Tinyville", "state": "Alabama"}}
    ]

    assert geocoding.forward("Tinyville")[0]["city"] == "Tinyville"


def test_forward_skips_results_without_a_place_name(nominatim):
    nominatim.response.json.return_value = [
        {"lat": "1", "lon": "2", "address": {"road": "Main St"}}
    ]

    assert geocoding.forward("Main St") == []


def test_forward_caches_equivalent_queries(nominatim):
    geocoding.forward("Nashville")
    geocoding.forward("  nashville ")

    assert nominatim.call_count == 1


def test_forward_does_not_cache_empty_results(nominatim):
    nominatim.response.json.return_value = []

    geocoding.forward("zzzzqqxx")
    geocoding.forward("zzzzqqxx")

    assert nominatim.call_count == 2


def test_forward_sends_identifying_user_agent_and_timeout(nominatim):
    geocoding.forward("Nashville")

    assert nominatim.call_args.kwargs["headers"]["User-Agent"]
    assert "timeout" in nominatim.call_args.kwargs


def test_forward_raises_geocoding_error_on_network_failure(nominatim):
    nominatim.side_effect = requests.ConnectionError

    with pytest.raises(geocoding.GeocodingError):
        geocoding.forward("Nashville")


def test_forward_raises_geocoding_error_on_invalid_json(nominatim):
    nominatim.response.json.side_effect = ValueError("not json")

    with pytest.raises(geocoding.GeocodingError):
        geocoding.forward("Nashville")
