import json

import pytest

from jarvis import tools


def test_calculator():
    assert tools.calculate("(1250 * 0.2) + 15") == "265.0"
    assert tools.calculate("2 ** 10") == "1024"
    assert tools.calculate("-7 // 2") == "-4"


@pytest.mark.parametrize("expr", ["__import__('os').system('dir')", "open('x')", "a + 1", "9 ** 999999"])
def test_calculator_blocks_code(expr):
    assert tools.run_tool("calculate", {"expression": expr}).startswith("Error")


def test_unknown_tool_and_bad_args():
    assert tools.run_tool("nope", {}).startswith("Error: unknown tool")
    assert tools.run_tool("calculate", {}).startswith("Error")


def test_time_has_timezone():
    assert "(GMT)" in tools.get_time("Europe/London") or "(BST)" in tools.get_time("Europe/London")


def test_notes_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_NOTES", str(tmp_path / "notes.json"))
    assert tools.add_note("Renew passport") == "Saved note 1"
    assert json.loads(tools.run_tool("list_notes", {}))[0]["text"] == "Renew passport"


def test_weather_parses_open_meteo(monkeypatch):
    def fake(url):
        if "geocoding" in url:
            return {"results": [{"name": "Tilbury", "country": "United Kingdom", "latitude": 51.46, "longitude": 0.36}]}
        return {"current": {"temperature_2m": 6.1, "wind_speed_10m": 18.0, "weather_code": 3},
                "daily": {"temperature_2m_max": [8.0], "temperature_2m_min": [2.5], "precipitation_probability_max": [40]}}
    monkeypatch.setattr(tools, "_get_json", fake)
    w = tools.get_weather("Tilbury")
    assert w["place"] == "Tilbury, United Kingdom" and w["high_c"] == 8.0 and w["rain_chance_pct"] == 40


def test_every_tool_has_a_valid_schema():
    for t in tools.REGISTRY.values():
        spec = t.spec()
        assert spec["input_schema"]["type"] == "object"
        assert set(spec["input_schema"]["required"]) <= set(spec["input_schema"]["properties"])
