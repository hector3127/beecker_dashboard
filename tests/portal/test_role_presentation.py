"""Roles de presentación uniformes; los datos fuente conservan sus claves."""

from django.template import Context, Template

from apps.portal.templatetags.presentation_labels import role_label


def test_role_abbreviations_and_unknown_labels():
    for value, expected in [
        ("Dev", "DEV"),
        ("Developer", "DEV"),
        ("Arq", "ARQ"),
        ("Scrum Master", "SM"),
        ("Business Analyst", "BA"),
        ("Tester", "QA"),
        ("Otro rol", "Otro rol"),
        (None, "—"),
    ]:
        assert role_label(value) == expected


def test_hours_partial_loads_its_own_role_filter():
    rendered = Template(
        '{% include "partials/resource_hours_table.html" %}'
    ).render(Context({"hours_rows": [{"name": "Ana", "role": "Dev"}]}))
    assert "Horas facturables registradas" in rendered
    assert '>DEV</td>' in rendered
