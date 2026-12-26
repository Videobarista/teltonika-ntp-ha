"""Tests for the Silver and Gold quality scale rules of the Teltonika NTP Server integration."""

from __future__ import annotations

import json
import logging
from pathlib import Path
import re
from unittest.mock import AsyncMock, MagicMock

import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.teltonika_ntp import binary_sensor, sensor
from custom_components.teltonika_ntp.api import (
    TeltonikaAuthError,
    TeltonikaCertificateError,
    TeltonikaConnectionError,
)
from custom_components.teltonika_ntp.const import DOMAIN, SCAN_INTERVAL
from custom_components.teltonika_ntp.ntp import NtpTimeoutError
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

INTEGRATION = Path(__file__).parents[1] / "custom_components" / DOMAIN
STRINGS = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _tick(hass: HomeAssistant, coordinator: object) -> None:
    """Move time on to the next poll."""
    async_fire_time_changed(hass, dt_util.utcnow() + coordinator.update_interval)
    await hass.async_block_till_done()


# --- parallel-updates -----------------------------------------------------------------


def test_parallel_updates_in_every_platform() -> None:
    """Every platform declares PARALLEL_UPDATES; the coordinator does the polling."""
    assert sensor.PARALLEL_UPDATES == 0
    assert binary_sensor.PARALLEL_UPDATES == 0


# --- entity-unavailable / log-when-unavailable ----------------------------------------


async def test_unavailable_and_logged_once(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A device that goes away makes every entity unavailable, logged once each way."""
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    caplog.clear()
    caplog.set_level(logging.INFO)

    mock_ntp.side_effect = NtpTimeoutError("no reply")
    mock_client.async_get_public_info.side_effect = TeltonikaConnectionError("down")
    await _tick(hass, coordinator)
    await _tick(hass, coordinator)

    for entity_id in (
        "sensor.ntp001_synchronization",
        "sensor.ntp001_stratum",
        "binary_sensor.ntp001_ntp_service",
        "binary_sensor.ntp001_time_sync",
    ):
        assert hass.states.get(entity_id).state == STATE_UNAVAILABLE
    offline = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(offline) == 1
    assert "NTP001" in offline[0].getMessage()

    caplog.clear()
    mock_ntp.side_effect = None
    mock_client.async_get_public_info.side_effect = None
    await _tick(hass, coordinator)
    await _tick(hass, coordinator)

    assert hass.states.get("sensor.ntp001_synchronization").state == "synchronized"
    recovered = [r for r in caplog.records if "recovered" in r.getMessage()]
    assert len(recovered) == 1
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


async def test_ntp_values_unavailable_while_service_is_down(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """With the device up but NTP silent, only the NTP values go unavailable."""
    await _setup(hass, mock_config_entry)
    mock_ntp.side_effect = NtpTimeoutError("no reply")
    await _tick(hass, mock_config_entry.runtime_data)

    assert hass.states.get("sensor.ntp001_synchronization").state == "no_response"
    assert hass.states.get("binary_sensor.ntp001_ntp_service").state == "off"
    assert hass.states.get("binary_sensor.ntp001_time_sync").state == "on"
    for key in ("stratum", "reference", "offset", "last_gps_sync", "maximum_error"):
        assert hass.states.get(f"sensor.ntp001_{key}").state == STATE_UNAVAILABLE


# --- entity-category / entity-device-class / entity-disabled-by-default ----------------


async def test_entity_registry_settings(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Categories, device classes and disabled-by-default entities are set."""
    await _setup(hass, mock_config_entry)
    registry = er.async_get(hass)

    for key in ("round_trip_delay", "root_dispersion"):
        entry = registry.async_get(f"sensor.ntp001_{key}")
        assert entry is not None
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert entry.entity_category is EntityCategory.DIAGNOSTIC
        assert hass.states.get(f"sensor.ntp001_{key}") is None

    for key in ("synchronization", "offset", "maximum_error", "last_gps_sync"):
        entry = registry.async_get(f"sensor.ntp001_{key}")
        assert entry is not None
        assert entry.disabled_by is None
        assert entry.entity_category is None

    offset = hass.states.get("sensor.ntp001_offset")
    assert offset.attributes["device_class"] == SensorDeviceClass.DURATION
    assert offset.attributes["unit_of_measurement"] == "ms"


async def test_disabled_sensors_work_when_enabled(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Enabling a disabled-by-default sensor gives it a value after a reload."""
    await _setup(hass, mock_config_entry)
    registry = er.async_get(hass)
    for key in ("round_trip_delay", "root_dispersion"):
        registry.async_update_entity(f"sensor.ntp001_{key}", disabled_by=None)
    assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert float(hass.states.get("sensor.ntp001_round_trip_delay").state) == pytest.approx(4.0)
    assert float(hass.states.get("sensor.ntp001_root_dispersion").state) == pytest.approx(1.3)


# --- exception-translations -----------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "state", "translation_key"),
    [
        (TeltonikaConnectionError("down"), ConfigEntryState.SETUP_RETRY, "status_unavailable"),
        (TeltonikaAuthError("denied"), ConfigEntryState.SETUP_ERROR, "auth_failed"),
        (
            TeltonikaCertificateError("changed"),
            ConfigEntryState.SETUP_ERROR,
            "certificate_mismatch",
        ),
    ],
)
async def test_setup_errors_are_translated(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
    error: Exception,
    state: ConfigEntryState,
    translation_key: str,
) -> None:
    """Setup errors carry a translation key that exists in strings.json."""
    mock_client.async_get_device_status.side_effect = error
    mock_config_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)

    assert mock_config_entry.state is state
    assert mock_config_entry.error_reason_translation_domain == DOMAIN
    assert mock_config_entry.error_reason_translation_key == translation_key
    assert translation_key in STRINGS["exceptions"]
    assert mock_config_entry.error_reason_translation_placeholders["name"] == "NTP001"


async def test_unreadable_certificate_is_translated(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_fingerprint: AsyncMock,
) -> None:
    """Failing to pin a legacy entry's certificate gives a translated retry reason."""
    mock_fingerprint.side_effect = TeltonikaConnectionError("no TLS")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="NTP001",
        unique_id="1234567890",
        data={"host": "https://192.0.2.10", "username": "u", "password": "p"},
    )
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert entry.error_reason_translation_key == "certificate_unreadable"
    assert entry.error_reason_translation_placeholders["error"] == "no TLS"


@pytest.mark.parametrize(
    ("error", "translation_key"),
    [
        (TeltonikaConnectionError("down"), "device_unreachable"),
        (TeltonikaCertificateError("changed"), "certificate_mismatch"),
    ],
)
async def test_update_errors_are_translated(
    hass: HomeAssistant,
    mock_client: MagicMock,
    mock_ntp: AsyncMock,
    mock_config_entry: MockConfigEntry,
    error: Exception,
    translation_key: str,
) -> None:
    """Polling errors carry a translation key with the device name."""
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    mock_ntp.side_effect = NtpTimeoutError("no reply")
    mock_client.async_get_public_info.side_effect = error
    await coordinator.async_refresh()

    exc = coordinator.last_exception
    assert exc is not None
    assert exc.translation_domain == DOMAIN
    assert exc.translation_key == translation_key
    assert exc.translation_placeholders["name"] == "NTP001"


def test_every_translation_key_in_code_exists() -> None:
    """Every translation_key used in the code has an English and a Dutch text."""
    used = set()
    for path in INTEGRATION.glob("*.py"):
        used |= set(re.findall(r'translation_key="([a-z_]+)"', path.read_text("utf-8")))
    translations = {
        name: json.loads((INTEGRATION / "translations" / f"{name}.json").read_text("utf-8"))
        for name in ("en", "nl")
    }
    for key in used:
        in_any = (
            key in STRINGS["exceptions"]
            or key in STRINGS["entity"]["sensor"]
            or key in STRINGS["entity"]["binary_sensor"]
        )
        assert in_any, key
    for texts in translations.values():
        assert texts["exceptions"].keys() == STRINGS["exceptions"].keys()
        for value in texts["exceptions"].values():
            assert "{name}" in value["message"]


# --- icon-translations ----------------------------------------------------------------


def test_every_entity_has_an_icon_or_device_class() -> None:
    """icons.json covers every entity that has no device class icon of its own."""
    icons = json.loads((INTEGRATION / "icons.json").read_text(encoding="utf-8"))["entity"]
    for description in sensor.SENSORS:
        if description.device_class is None or description.device_class in (
            SensorDeviceClass.ENUM,
            SensorDeviceClass.DURATION,
        ):
            assert description.translation_key in icons["sensor"], description.key
    for description in binary_sensor.BINARY_SENSORS:
        assert description.translation_key in icons["binary_sensor"], description.key


# --- discovery-update-info / reconfiguration-flow are in test_config_flow.py ----------


def test_scan_interval_is_one_minute() -> None:
    """The documented update interval (README, Data updates) matches the code."""
    assert SCAN_INTERVAL.total_seconds() == 60
