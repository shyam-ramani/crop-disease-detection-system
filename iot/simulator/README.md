# Smart Crop Health — Virtual IoT Sensor Simulator (Phase 8)

Standalone MQTT device simulator that replaces physical ESP32 sensor nodes during development and testing. It communicates strictly via MQTT (`v1/farms/{farmId}/devices/{deviceKey}/*`) and **never writes directly to PostgreSQL**.

## Supported Sensors
- `temperature` (`°C`)
- `humidity` (`%`)
- `soilMoisture` (`%`)
- `soilTemperature` (`°C`)
- `lightIntensity` (`lux`)
- `leafWetness` (`%`)

## Running Locally

```bash
cp .env.example .env
cp devices.example.json devices.json
npm install
npm start
```

## Automated Tests

```bash
npm test
```

## Scenarios
Set `SCENARIO=<name>`:
- Normal & stress conditions: `normal`, `high_temperature`, `high_humidity`, `low_soil_moisture`, `prolonged_leaf_wetness`, `device_reconnection`, `multi_device_concurrent`
- Fault-injection (requires `ALLOW_FAULT_INJECTION=true` and forbidden in `NODE_ENV=production`): `missing_readings`, `duplicate_telemetry`, `malformed_telemetry`, `delayed_telemetry`, `out_of_order_telemetry`, `device_offline`, `broker_restart`, `backend_unavailable`
