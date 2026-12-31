"""Tools Jarvis can call. Each tool is a plain Python function registered with a
JSON schema, so the language model can decide when to use it and with what inputs."""
from __future__ import annotations

import ast
import json
import operator
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    fn: Callable[..., Any]

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}


REGISTRY: dict[str, Tool] = {}


def tool(name: str, description: str, properties: dict | None = None, required: list[str] | None = None):
    def wrap(fn):
        REGISTRY[name] = Tool(name, description, {"type": "object", "properties": properties or {}, "required": required or []}, fn)
        return fn
    return wrap


def run_tool(name: str, args: dict) -> str:
    """Run a tool and always return text, so a failing tool never crashes the agent."""
    if name not in REGISTRY:
        return f"Error: unknown tool '{name}'"
    try:
        result = REGISTRY[name].fn(**args)
        return result if isinstance(result, str) else json.dumps(result)
    except Exception as e:  # report the problem back to the model so it can recover
        return f"Error: {type(e).__name__}: {e}"


# ---------- time ----------
@tool("get_time", "Current date and time in a timezone.",
      {"timezone": {"type": "string", "description": "IANA timezone, e.g. Europe/London"}})
def get_time(timezone: str = "Europe/London") -> str:
    return datetime.now(ZoneInfo(timezone)).strftime("%A %d %B %Y, %H:%M (%Z)")


# ---------- calculator (safe: no eval) ----------
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        if isinstance(node.op, ast.Pow) and abs(_eval(node.right)) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / // % ** are allowed")


@tool("calculate", "Evaluate an arithmetic expression exactly.",
      {"expression": {"type": "string", "description": "e.g. (1250 * 0.2) + 15"}}, ["expression"])
def calculate(expression: str) -> str:
    value = _eval(ast.parse(expression, mode="eval"))
    return str(round(value, 10) if isinstance(value, float) else value)


# ---------- weather (Open-Meteo, no API key) ----------
def _get_json(url: str) -> dict:
    with urlopen(url, timeout=10) as r:
        return json.load(r)


@tool("get_weather", "Current weather and today's forecast for a place.",
      {"place": {"type": "string", "description": "Town or city, e.g. Tilbury"}}, ["place"])
def get_weather(place: str) -> dict:
    geo = _get_json("https://geocoding-api.open-meteo.com/v1/search?" + urlencode({"name": place, "count": 1}))
    if not geo.get("results"):
        return {"error": f"Place not found: {place}"}
    g = geo["results"][0]
    q = {"latitude": g["latitude"], "longitude": g["longitude"], "timezone": "auto",
         "current": "temperature_2m,wind_speed_10m,weather_code",
         "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max", "forecast_days": 1}
    w = _get_json("https://api.open-meteo.com/v1/forecast?" + urlencode(q))
    return {"place": f"{g['name']}, {g.get('country', '')}", "now_c": w["current"]["temperature_2m"],
            "wind_kmh": w["current"]["wind_speed_10m"], "high_c": w["daily"]["temperature_2m_max"][0],
            "low_c": w["daily"]["temperature_2m_min"][0], "rain_chance_pct": w["daily"]["precipitation_probability_max"][0]}


# ---------- notes (local JSON file) ----------
def _notes_path() -> Path:
    return Path(os.environ.get("JARVIS_NOTES", Path.home() / ".jarvis" / "notes.json"))


def _load_notes() -> list[dict]:
    p = _notes_path()
    return json.loads(p.read_text()) if p.exists() else []


@tool("add_note", "Save a note or to-do for later.", {"text": {"type": "string"}}, ["text"])
def add_note(text: str) -> str:
    notes = _load_notes()
    notes.append({"id": len(notes) + 1, "text": text, "created": datetime.now().isoformat(timespec="minutes")})
    _notes_path().parent.mkdir(parents=True, exist_ok=True)
    _notes_path().write_text(json.dumps(notes, indent=2))
    return f"Saved note {len(notes)}"


@tool("list_notes", "List saved notes and to-dos.")
def list_notes() -> list[dict]:
    return _load_notes()
