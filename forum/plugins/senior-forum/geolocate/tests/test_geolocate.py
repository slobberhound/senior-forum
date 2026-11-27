
from django.test import RequestFactory

from misago.users.profilefields.default import LocationField


def test_location_field_has_correct_name_and_label():
    field = LocationField()

    assert field.fieldname == "location"
    assert str(field.label) == "Location"


def test_location_field_accepts_a_city_name():
    field = LocationField()

    request = RequestFactory().get("/")
    result = field.clean(request, None, "Tuscaloosa, Alabama")

    assert result == "Tuscaloosa, Alabama"


def test_location_field_accepts_an_empty_value():
    field = LocationField()

    request = RequestFactory().get("/")
    result = field.clean(request, None, "")

    assert result == ""
