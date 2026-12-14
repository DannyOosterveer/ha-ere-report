"""Config flow for the ERE charging report integration."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.components.sensor import (
    ATTR_STATE_CLASS,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import ATTR_DEVICE_CLASS, ATTR_UNIT_OF_MEASUREMENT, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    selector,
)
import voluptuous as vol

from .const import (
    CONF_ADDRESS,
    CONF_AUTO_REPORT,
    CONF_CHARGER_BRAND,
    CONF_CHARGER_MODEL,
    CONF_CHARGER_SERIAL,
    CONF_EAN,
    CONF_ENERGY_ENTITY,
    CONF_HOLDER_NAME,
    CONF_IDLE_MINUTES,
    CONF_POSTCODE_CITY,
    CONF_PUSH_TARGETS,
    CONF_REPORT_LANGUAGE,
    DEFAULT_IDLE_MINUTES,
    DOMAIN,
)
from .phones import async_admin_phones
from .report_text import DEFAULT_LANGUAGE, LANGUAGES

TEXT_FIELDS = (
    CONF_HOLDER_NAME,
    CONF_ADDRESS,
    CONF_POSTCODE_CITY,
    CONF_EAN,
    CONF_CHARGER_BRAND,
    CONF_CHARGER_MODEL,
    CONF_CHARGER_SERIAL,
)

# Integrations that expose an EV charger's own kWh meter.
CHARGER_PLATFORMS = {
    "alfen_wallbox",
    "charge_amps",
    "easee",
    "evcc",
    "goecharger",
    "go_echarger",
    "keba",
    "myenergi",
    "ocpp",
    "openevse",
    "peblar",
    "smartevse",
    "tesla_wall_connector",
    "wallbox",
    "webasto",
    "zaptec",
}
CHARGER_KEYWORDS = (
    "laadpaal",
    "laadpunt",
    "laadstation",
    "charger",
    "charge_point",
    "chargepoint",
    "charging",
    "wallbox",
    "evse",
    "zappi",
    "socket",
)
# Short words match whole words only: "ev" must not match "level" or "Eve".
CHARGER_WORDS = {"ev", "auto", "car"}
ENERGY_UNITS = {"Wh", "kWh", "MWh"}
OTHER_SENSOR = "other_sensor"


def _charger_meter_candidates(hass: HomeAssistant) -> dict[str, str]:
    """Cumulative energy sensors that look like an EV charger's meter.

    Besides sensors of charger integrations and names with charger words,
    stand-alone kWh meters count when their name ties them to the car
    ("auto", "car", "ev"), like a HomeWizard meter on the charger's group.
    """
    registry = er.async_get(hass)
    candidates = {}
    for state in hass.states.async_all("sensor"):
        attrs = state.attributes
        if (
            attrs.get(ATTR_DEVICE_CLASS) != SensorDeviceClass.ENERGY
            or attrs.get(ATTR_STATE_CLASS) != SensorStateClass.TOTAL_INCREASING
            or attrs.get(ATTR_UNIT_OF_MEASUREMENT) not in ENERGY_UNITS
        ):
            continue
        entry = registry.async_get(state.entity_id)
        haystack = f"{state.entity_id} {state.name}".lower()
        words = set(re.split(r"[^a-z0-9]+", haystack))
        if (
            (entry and entry.platform in CHARGER_PLATFORMS)
            or any(keyword in haystack for keyword in CHARGER_KEYWORDS)
            or words & CHARGER_WORDS
        ):
            candidates[state.entity_id] = state.name
    return dict(sorted(candidates.items()))


def _user_schema(candidates: dict[str, str]) -> vol.Schema:
    """Name plus the sensor: a shortlist with an escape to every energy sensor."""
    schema: dict[Any, Any] = {vol.Required(CONF_NAME): selector.TextSelector()}
    if candidates:
        options = [
            selector.SelectOptionDict(value=entity_id, label=f"{name} ({entity_id})")
            for entity_id, name in candidates.items()
        ]
        options.append(
            selector.SelectOptionDict(value=OTHER_SENSOR, label=OTHER_SENSOR)
        )
        schema[vol.Required(CONF_ENERGY_ENTITY)] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=options,
                translation_key="energy_entity",
                mode=selector.SelectSelectorMode.LIST,
            )
        )
    else:
        schema[vol.Required(CONF_ENERGY_ENTITY)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="energy")
        )
    return vol.Schema(schema)


def _device_details(hass: HomeAssistant, entity_id: str) -> dict[str, str]:
    """Brand, model and serial number of the device the meter sensor belongs to."""
    entity = er.async_get(hass).async_get(entity_id)
    if not entity or not entity.device_id:
        return {}
    if not (device := dr.async_get(hass).async_get(entity.device_id)):
        return {}
    found = {
        CONF_CHARGER_BRAND: device.manufacturer,
        CONF_CHARGER_MODEL: device.model,
        CONF_CHARGER_SERIAL: device.serial_number,
    }
    return {key: value for key, value in found.items() if value}


def _details_schema(
    defaults: dict[str, Any], with_tuning: bool, phones: dict[str, str]
) -> vol.Schema:
    schema: dict[Any, Any] = {
        vol.Optional(
            field, description={"suggested_value": defaults.get(field, "")}
        ): selector.TextSelector()
        for field in TEXT_FIELDS
    }
    schema[
        vol.Required(
            CONF_REPORT_LANGUAGE,
            default=defaults.get(CONF_REPORT_LANGUAGE, DEFAULT_LANGUAGE),
        )
    ] = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=list(LANGUAGES),
            translation_key=CONF_REPORT_LANGUAGE,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    if with_tuning:
        schema[
            vol.Required(CONF_AUTO_REPORT, default=defaults.get(CONF_AUTO_REPORT, True))
        ] = selector.BooleanSelector()
    if phones:
        # Until the user saves a choice, every administrator's phone is used.
        chosen = defaults.get(CONF_PUSH_TARGETS, list(phones))
        schema[
            vol.Optional(CONF_PUSH_TARGETS, default=[p for p in chosen if p in phones])
        ] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=service, label=name)
                    for service, name in phones.items()
                ],
                multiple=True,
                mode=selector.SelectSelectorMode.LIST,
            )
        )
    if with_tuning:
        schema[
            vol.Required(
                CONF_IDLE_MINUTES,
                default=defaults.get(CONF_IDLE_MINUTES, DEFAULT_IDLE_MINUTES),
            )
        ] = selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=240,
                step=1,
                unit_of_measurement="min",
                mode=selector.NumberSelectorMode.BOX,
            )
        )
    return vol.Schema(schema)


def _clean(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Normalise the details and validate the EAN (18 digits, optional)."""
    data = dict(user_input)
    for field in TEXT_FIELDS:
        data[field] = str(data.get(field, "")).strip()
    data[CONF_EAN] = data[CONF_EAN].replace(" ", "")
    errors = {}
    if data[CONF_EAN] and not (data[CONF_EAN].isdigit() and len(data[CONF_EAN]) == 18):
        errors[CONF_EAN] = "invalid_ean"
    return data, errors


class EreReportConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a charge point: pick the meter, then enter the report details."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> EreReportOptionsFlow:
        return EreReportOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        candidates = _charger_meter_candidates(self.hass)
        if user_input is not None:
            self._data = user_input
            if user_input[CONF_ENERGY_ENTITY] == OTHER_SENSOR:
                return await self.async_step_sensor()
            await self.async_set_unique_id(user_input[CONF_ENERGY_ENTITY])
            self._abort_if_unique_id_configured()
            return await self.async_step_details()
        return self.async_show_form(
            step_id="user",
            data_schema=_user_schema(candidates),
            errors=errors,
            description_placeholders={"candidates": str(len(candidates))},
        )

    async def async_step_sensor(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick from every energy sensor, for meters the shortlist missed."""
        if user_input is not None:
            self._data[CONF_ENERGY_ENTITY] = user_input[CONF_ENERGY_ENTITY]
            await self.async_set_unique_id(user_input[CONF_ENERGY_ENTITY])
            self._abort_if_unique_id_configured()
            return await self.async_step_details()
        return self.async_show_form(
            step_id="sensor",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ENERGY_ENTITY): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain="sensor", device_class="energy"
                        )
                    )
                }
            ),
        )

    async def async_step_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            options, errors = _clean(user_input)
            if not errors:
                return self.async_create_entry(
                    title=self._data[CONF_NAME],
                    data={CONF_ENERGY_ENTITY: self._data[CONF_ENERGY_ENTITY]},
                    options=options,
                )
        defaults = user_input or _device_details(
            self.hass, self._data[CONF_ENERGY_ENTITY]
        )
        return self.async_show_form(
            step_id="details",
            data_schema=_details_schema(
                defaults, with_tuning=False, phones=await async_admin_phones(self.hass)
            ),
            errors=errors,
        )


class EreReportOptionsFlow(OptionsFlow):
    """Edit the report details and session detection settings."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            options, errors = _clean(user_input)
            if not errors:
                return self.async_create_entry(data=options)
        if user_input is None:
            # Fill gaps with what Home Assistant knows about the charger.
            saved = {
                key: value
                for key, value in self.config_entry.options.items()
                if value not in ("", None)
            }
            device = _device_details(
                self.hass, self.config_entry.data[CONF_ENERGY_ENTITY]
            )
            user_input = {**device, **saved}
        return self.async_show_form(
            step_id="init",
            data_schema=_details_schema(
                user_input, with_tuning=True, phones=await async_admin_phones(self.hass)
            ),
            errors=errors,
        )
