# Smart Crop Health — Eclipse Mosquitto Broker Setup

## Local Development Broker

For local testing alongside `iot/simulator` and `backend`:

```bash
docker run --rm -it \
  -p 1883:1883 \
  -v "$(pwd)/config:/mosquitto/config" \
  eclipse-mosquitto:2
```

For quick local dev without password file setup, mount a temporary dev override with `allow_anonymous true` ONLY on `127.0.0.1` — never in staging or production.

## Generating Device Passwords (`pwfile`)

```bash
mosquitto_passwd -b /mosquitto/config/pwfile smart-crop-backend "<MQTT_PASSWORD>"
mosquitto_passwd -b /mosquitto/config/pwfile "<deviceKey>" "<deviceSecret>"
```

See `docs/iot/04_MQTT_CONTRACT.md` for topic hierarchy, QoS, LWT, and payload schemas.
