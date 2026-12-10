"""Revisión de salud: las pruebas nunca consultan el tiempo de verdad en internet."""

import httpx
import pytest

from app import agenda


def test_weather_never_goes_to_internet_in_tests():
    with pytest.raises(httpx.ConnectError):
        agenda.fetch_weather("Medellín")
