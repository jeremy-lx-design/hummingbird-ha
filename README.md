# Hummingbird for Home Assistant

Home Assistant integration for the [Hummingbird](https://gitlab.com/jeremy-lx-design1/hummingbird) 8-channel PWM fan
controller. Local push: Home Assistant talks to the board directly over your network. No cloud, no MQTT broker.

## Install

**HACS:** HACS → ⋮ → Custom repositories → `https://github.com/jeremy-lx-design/hummingbird-ha`, type *Integration*.
Install **Hummingbird**, restart Home Assistant.

**By hand:** copy `custom_components/hummingbird` into your Home Assistant's `config/custom_components/`, restart.

## Add a board

1. Put the board on Wi-Fi: the Hummingbird app, or Home Assistant itself (*Improv via BLE* offers new boards
   when a Bluetooth adapter or proxy is near).
2. Home Assistant finds it on its own: **Settings → Devices & services → Discovered → Hummingbird → Add**.
3. Click **Submit**, then press **BOOT** on the board within 30 s (the channel lights chase while it waits). Done.

If it isn't discovered (different subnet, mDNS blocked), add it by address: *Add integration → Hummingbird*.

## Entities

| Entity | |
|---|---|
| Fan *n* | on/off and speed (% of the fan's learned top speed; fans without a tach: duty) |
| Fan *n* speed | measured RPM |
| Fan *n* target speed | exact RPM to hold (configuration) |
| Fan *n* stalled | problem: driven but not turning |
| Fan *n* duty | PWM duty (diagnostic, disabled by default) |
| Supply voltage, Supply | 12 V normally; on 5 V the fans are limited to 50 % |
| Stealth mode, LED brightness, Identify | the board's lights |
| Wi-Fi signal | diagnostic, disabled by default |

Channel entities appear once a channel is in use (its fan's tach was seen, or it was marked in use in the app).

## Development

The protocol lives in the [hummingbird-protocol](https://gitlab.com/jeremy-lx-design1/hummingbird/hummingbird-protocol)
submodule. HACS downloads don't include submodules, so `sync_protocol.sh` copies its Python package into
`custom_components/hummingbird/hummingbird_protocol/`: after bumping `protocol/`, run it and commit.

Source: [GitLab](https://gitlab.com/jeremy-lx-design1/hummingbird/hummingbird-ha), mirrored to
[GitHub](https://github.com/jeremy-lx-design/hummingbird-ha) for HACS.

## Tests

`pip install pytest-homeassistant-custom-component`, then `HB_HOST=<board ip> HB_ID=<board id> pytest tests`: config flow (zeroconf
and manual) and every entity, against a real board. Without those variables the tests are skipped.

## License

MIT, see [LICENSE](LICENSE).
