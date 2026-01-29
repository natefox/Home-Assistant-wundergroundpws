"""Tests for WundergroundPWS sensor unit of measurement handling."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock, PropertyMock, patch
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import UnitOfIrradiance


class TestSensorDescriptions:
    """Test sensor description configurations."""

    def test_solar_radiation_has_unit_fn(self):
        """Test that solar radiation sensor has a unit_fn that returns valid unit."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        solar_sensor = None
        for desc in obs_sensor_descriptions:
            if desc.key == "solarRadiation":
                solar_sensor = desc
                break

        assert solar_sensor is not None, "solarRadiation sensor description not found"
        assert solar_sensor.device_class == SensorDeviceClass.IRRADIANCE

        # Test unit_fn returns valid unit for both metric and imperial
        unit_metric = solar_sensor.unit_fn(True)
        unit_imperial = solar_sensor.unit_fn(False)

        assert unit_metric == UnitOfIrradiance.WATTS_PER_SQUARE_METER, \
            f"Expected W/m², got {unit_metric}"
        assert unit_imperial == UnitOfIrradiance.WATTS_PER_SQUARE_METER, \
            f"Expected W/m², got {unit_imperial}"

    def test_all_irradiance_sensors_have_valid_units(self):
        """Test all sensors with IRRADIANCE device class have valid unit_fn."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        for desc in obs_sensor_descriptions:
            if desc.device_class == SensorDeviceClass.IRRADIANCE:
                unit = desc.unit_fn(True)
                assert unit in [UnitOfIrradiance.WATTS_PER_SQUARE_METER,
                               UnitOfIrradiance.BTUS_PER_HOUR_SQUARE_FOOT], \
                    f"Sensor {desc.key} has invalid unit {unit} for IRRADIANCE device class"

    def test_sensors_with_device_class_have_unit_fn(self):
        """Test that sensors with device_class have matching unit_fn."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        device_class_sensors = [d for d in obs_sensor_descriptions if d.device_class is not None]

        for desc in device_class_sensors:
            # unit_fn should return a non-None value for sensors with device_class
            unit = desc.unit_fn(True)
            assert unit is not None, \
                f"Sensor {desc.key} has device_class {desc.device_class} but unit_fn returns None"


class TestSensorEntityUnit:
    """Test that WundergroundPWSSensor properly sets native_unit_of_measurement."""

    @pytest.fixture
    def mock_hass(self):
        """Create a mock Home Assistant instance."""
        hass = MagicMock()
        hass.config.units = MagicMock()
        return hass

    @pytest.fixture
    def mock_coordinator(self, mock_hass):
        """Create a mock coordinator."""
        coordinator = MagicMock()
        coordinator.hass = mock_hass
        coordinator.pws_id = "TESTPWS"
        coordinator.unit_system = "metric"
        coordinator.data = {
            "observations": [{
                "solarRadiation": 500,
                "humidity": 50,
                "stationID": "TESTPWS",
                "neighborhood": "Test Area",
                "obsTimeLocal": "2024-01-01 12:00:00",
                "uv": 5,
                "winddir": 180,
                "metric": {
                    "temp": 20,
                    "dewpt": 15,
                    "heatIndex": 22,
                    "windChill": 18,
                    "windSpeed": 10,
                    "windGust": 15,
                    "pressure": 1013,
                    "precipRate": 0,
                    "precipTotal": 0,
                    "elev": 100,
                }
            }]
        }
        coordinator._tranfile = {"daypart": {}}
        return coordinator

    def test_solar_radiation_unit_set_with_data(self, mock_coordinator, mock_hass):
        """Test unit is set when sensor data is available."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        # Find solar radiation description
        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        # Mock METRIC_SYSTEM comparison
        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                sensor = WundergroundPWSSensor(mock_coordinator, solar_desc)

                assert hasattr(sensor, '_attr_native_unit_of_measurement'), \
                    "Sensor should have _attr_native_unit_of_measurement attribute"
                assert sensor._attr_native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER, \
                    f"Expected W/m², got {sensor._attr_native_unit_of_measurement}"

    def test_solar_radiation_unit_set_with_none_data(self, mock_coordinator, mock_hass):
        """Test unit is set even when sensor data is None."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        # Set solarRadiation to None to simulate missing data
        mock_coordinator.data["observations"][0]["solarRadiation"] = None

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                sensor = WundergroundPWSSensor(mock_coordinator, solar_desc)

                # THIS IS THE KEY TEST: unit should be set regardless of data
                assert hasattr(sensor, '_attr_native_unit_of_measurement'), \
                    "Sensor should have _attr_native_unit_of_measurement even with None data"
                assert sensor._attr_native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER, \
                    f"Expected W/m², got {getattr(sensor, '_attr_native_unit_of_measurement', 'NOT SET')}"

    def test_solar_radiation_unit_set_with_missing_key(self, mock_coordinator, mock_hass):
        """Test unit is set even when sensor key is missing from data."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        # Remove solarRadiation key entirely
        del mock_coordinator.data["observations"][0]["solarRadiation"]

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                # This might raise KeyError - which would indicate a different bug
                try:
                    sensor = WundergroundPWSSensor(mock_coordinator, solar_desc)

                    # If we get here, check that unit is still set
                    assert hasattr(sensor, '_attr_native_unit_of_measurement'), \
                        "Sensor should have _attr_native_unit_of_measurement even with missing key"
                    assert sensor._attr_native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER
                except KeyError as e:
                    pytest.fail(f"Sensor initialization failed with KeyError: {e}")


class TestNativeUnitOfMeasurementProperty:
    """Test the native_unit_of_measurement property resolution."""

    def test_attr_takes_precedence_over_description(self):
        """Verify _attr_native_unit_of_measurement takes precedence."""
        from homeassistant.components.sensor import SensorEntity, SensorEntityDescription

        class TestSensor(SensorEntity):
            def __init__(self):
                self.entity_description = SensorEntityDescription(
                    key="test",
                    native_unit_of_measurement="description_unit"
                )
                self._attr_native_unit_of_measurement = "attr_unit"

        sensor = TestSensor()
        # In Home Assistant, _attr_ should take precedence
        assert sensor.native_unit_of_measurement == "attr_unit"

    def test_description_used_when_attr_not_set(self):
        """Verify entity_description.native_unit_of_measurement is used as fallback."""
        from homeassistant.components.sensor import SensorEntity, SensorEntityDescription

        class TestSensor(SensorEntity):
            def __init__(self):
                self.entity_description = SensorEntityDescription(
                    key="test",
                    native_unit_of_measurement="description_unit"
                )
                # Note: _attr_native_unit_of_measurement is NOT set

        sensor = TestSensor()
        assert sensor.native_unit_of_measurement == "description_unit"

    def test_none_when_nothing_set(self):
        """Verify None is returned when neither attr nor description unit is set."""
        from homeassistant.components.sensor import SensorEntity, SensorEntityDescription

        class TestSensor(SensorEntity):
            def __init__(self):
                self.entity_description = SensorEntityDescription(
                    key="test"
                    # native_unit_of_measurement not set, defaults to None
                )
                # _attr_native_unit_of_measurement also not set

        sensor = TestSensor()
        assert sensor.native_unit_of_measurement is None


class TestGetSensorData:
    """Test the _get_sensor_data helper function."""

    def test_get_observation_data(self):
        """Test getting observation data."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        sensors = {
            "observations": [{
                "solarRadiation": 500,
                "humidity": 50,
            }]
        }

        result = _get_sensor_data(sensors, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result == 500

    def test_get_observation_data_none_value(self):
        """Test getting observation data when value is None."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        sensors = {
            "observations": [{
                "solarRadiation": None,
                "humidity": 50,
            }]
        }

        result = _get_sensor_data(sensors, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result is None

    def test_get_conditions_data(self):
        """Test getting conditions data (nested under unit system)."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_CONDITIONS

        sensors = {
            "observations": [{
                "metric": {
                    "temp": 20,
                    "pressure": 1013,
                }
            }]
        }

        result = _get_sensor_data(sensors, "temp", "metric", FEATURE_CONDITIONS)
        assert result == 20


class TestNativeUnitPropertyResolution:
    """Test actual native_unit_of_measurement property on WundergroundPWSSensor."""

    @pytest.fixture
    def mock_hass(self):
        """Create a mock Home Assistant instance."""
        hass = MagicMock()
        hass.config.units = MagicMock()
        return hass

    @pytest.fixture
    def mock_coordinator(self, mock_hass):
        """Create a mock coordinator."""
        coordinator = MagicMock()
        coordinator.hass = mock_hass
        coordinator.pws_id = "TESTPWS"
        coordinator.unit_system = "metric"
        coordinator.data = {
            "observations": [{
                "solarRadiation": None,  # Simulate no data
                "humidity": 50,
                "stationID": "TESTPWS",
                "neighborhood": "Test Area",
                "obsTimeLocal": "2024-01-01 12:00:00",
                "uv": 5,
                "winddir": 180,
                "metric": {
                    "temp": 20,
                    "dewpt": 15,
                    "heatIndex": 22,
                    "windChill": 18,
                    "windSpeed": 10,
                    "windGust": 15,
                    "pressure": 1013,
                    "precipRate": 0,
                    "precipTotal": 0,
                    "elev": 100,
                }
            }]
        }
        coordinator._tranfile = {"daypart": {}}
        return coordinator

    def test_native_unit_property_returns_correct_value(self, mock_coordinator, mock_hass):
        """Test that native_unit_of_measurement property returns correct value."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                sensor = WundergroundPWSSensor(mock_coordinator, solar_desc)

                # Test the actual property, not just the attribute
                actual_unit = sensor.native_unit_of_measurement
                assert actual_unit is not None, \
                    f"native_unit_of_measurement should not be None, got {actual_unit}"
                assert actual_unit == UnitOfIrradiance.WATTS_PER_SQUARE_METER, \
                    f"Expected 'W/m²', got '{actual_unit}'"

    def test_entity_description_native_unit_is_none(self, mock_coordinator, mock_hass):
        """Verify entity_description.native_unit_of_measurement is None (so _attr_ must be set)."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        # The entity_description itself doesn't have native_unit_of_measurement set
        # It uses unit_fn instead, so native_unit_of_measurement should be None
        assert solar_desc.native_unit_of_measurement is None, \
            f"entity_description.native_unit_of_measurement should be None, got {solar_desc.native_unit_of_measurement}"

    def test_sensor_overrides_description_with_attr(self, mock_coordinator, mock_hass):
        """Test that sensor correctly overrides description unit with _attr_."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                sensor = WundergroundPWSSensor(mock_coordinator, solar_desc)

                # entity_description.native_unit_of_measurement is None
                assert sensor.entity_description.native_unit_of_measurement is None

                # But _attr_native_unit_of_measurement should be set
                assert hasattr(sensor, '_attr_native_unit_of_measurement')
                assert sensor._attr_native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER

                # And the property should return the _attr_ value
                assert sensor.native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER


class TestUnitFnDefinitions:
    """Test that unit_fn is properly defined for all sensors."""

    def test_observation_sensors_unit_fn(self):
        """Test unit_fn for observation sensors."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        expected_units = {
            "humidity": "%",  # PERCENTAGE
            "solarRadiation": "W/m²",  # UnitOfIrradiance.WATTS_PER_SQUARE_METER
            "uv": "UV index",  # UV_INDEX
            "winddir": "°",  # DEGREE
        }

        for desc in obs_sensor_descriptions:
            if desc.key in expected_units:
                unit = desc.unit_fn(True)  # Test with metric=True
                assert unit == expected_units[desc.key], \
                    f"Sensor {desc.key}: expected {expected_units[desc.key]}, got {unit}"

    def test_conditions_sensors_unit_fn_metric(self):
        """Test unit_fn for condition sensors returns correct metric units."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions
        from homeassistant.const import UnitOfTemperature, UnitOfSpeed, UnitOfPressure

        metric_units = {
            "temp": UnitOfTemperature.CELSIUS,
            "dewpt": UnitOfTemperature.CELSIUS,
            "windSpeed": UnitOfSpeed.KILOMETERS_PER_HOUR,
            "pressure": UnitOfPressure.MBAR,
        }

        for desc in obs_sensor_descriptions:
            if desc.key in metric_units:
                unit = desc.unit_fn(True)  # metric=True
                assert unit == metric_units[desc.key], \
                    f"Sensor {desc.key} (metric): expected {metric_units[desc.key]}, got {unit}"

    def test_conditions_sensors_unit_fn_imperial(self):
        """Test unit_fn for condition sensors returns correct imperial units."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions
        from homeassistant.const import UnitOfTemperature, UnitOfSpeed, UnitOfPressure

        imperial_units = {
            "temp": UnitOfTemperature.FAHRENHEIT,
            "dewpt": UnitOfTemperature.FAHRENHEIT,
            "windSpeed": UnitOfSpeed.MILES_PER_HOUR,
            "pressure": UnitOfPressure.INHG,
        }

        for desc in obs_sensor_descriptions:
            if desc.key in imperial_units:
                unit = desc.unit_fn(False)  # metric=False
                assert unit == imperial_units[desc.key], \
                    f"Sensor {desc.key} (imperial): expected {imperial_units[desc.key]}, got {unit}"


class TestGetSensorDataEdgeCases:
    """Test _get_sensor_data edge cases for robustness."""

    def test_missing_observation_key_returns_none(self):
        """Test that missing observation key returns None instead of KeyError."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        sensors = {
            "observations": [{
                "humidity": 50,
                # solarRadiation is missing
            }]
        }

        result = _get_sensor_data(sensors, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result is None

    def test_missing_conditions_key_returns_none(self):
        """Test that missing conditions key returns None instead of KeyError."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_CONDITIONS

        sensors = {
            "observations": [{
                "metric": {
                    "temp": 20,
                    # pressure is missing
                }
            }]
        }

        result = _get_sensor_data(sensors, "pressure", "metric", FEATURE_CONDITIONS)
        assert result is None

    def test_empty_observations_returns_none(self):
        """Test that empty observations array is handled gracefully."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        sensors = {
            "observations": []
        }

        result = _get_sensor_data(sensors, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result is None

    def test_missing_observations_key_returns_none(self):
        """Test that missing observations key is handled gracefully."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        sensors = {}  # No observations key at all

        result = _get_sensor_data(sensors, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result is None

    def test_none_sensors_returns_none(self):
        """Test that None sensors dict is handled gracefully."""
        from custom_components.wundergroundpws.sensor import _get_sensor_data
        from custom_components.wundergroundpws.const import FEATURE_OBSERVATIONS

        result = _get_sensor_data(None, "solarRadiation", "metric", FEATURE_OBSERVATIONS)
        assert result is None


class TestSensorInitializationOrder:
    """Test that sensor properties are set in correct order."""

    @pytest.fixture
    def mock_hass(self):
        """Create a mock Home Assistant instance."""
        hass = MagicMock()
        hass.config.units = MagicMock()
        return hass

    @pytest.fixture
    def mock_coordinator_empty_data(self, mock_hass):
        """Create a mock coordinator with minimal/empty data."""
        coordinator = MagicMock()
        coordinator.hass = mock_hass
        coordinator.pws_id = "TESTPWS"
        coordinator.unit_system = "metric"
        # Empty observations - simulates API not returning solar data
        coordinator.data = {
            "observations": [{}]
        }
        coordinator._tranfile = {"daypart": {}}
        return coordinator

    def test_unit_set_before_data_access(self, mock_coordinator_empty_data, mock_hass):
        """Test unit is set even when data access would fail."""
        from custom_components.wundergroundpws.wupws_obs_sensors import obs_sensor_descriptions

        solar_desc = next(d for d in obs_sensor_descriptions if d.key == "solarRadiation")

        with patch('custom_components.wundergroundpws.sensor.METRIC_SYSTEM', mock_hass.config.units):
            with patch('custom_components.wundergroundpws.sensor.generate_entity_id', return_value="sensor.test"):
                from custom_components.wundergroundpws.sensor import WundergroundPWSSensor

                # Should not raise any exception
                sensor = WundergroundPWSSensor(mock_coordinator_empty_data, solar_desc)

                # Unit should be set
                assert hasattr(sensor, '_attr_native_unit_of_measurement')
                assert sensor._attr_native_unit_of_measurement == UnitOfIrradiance.WATTS_PER_SQUARE_METER

                # Sensor data should be None
                assert sensor._sensor_data is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
