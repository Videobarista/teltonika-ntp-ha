# Teltonika NTP Server for Home Assistant

⭐ **Using or liking this integration? Give it a star on [GitHub](https://github.com/Videobarista/teltonika-ntp-ha)**, it helps others find it.

[![Hassfest](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/hassfest.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/hassfest.yml)
[![HACS validation](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/hacs.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/hacs.yml)
[![CodeQL](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/codeql.yml)
[![Ruff + Bandit](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/ruff.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/ruff.yml)
[![Tests](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/tests.yml)
[![HACS custom](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![quality scale: Gold (aligned)](https://img.shields.io/badge/quality%20scale-Gold%20%28aligned%29-ffd700.svg)](#quality-scale)
[![Local only](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/local-only.yml/badge.svg?branch=main)](https://github.com/Videobarista/teltonika-ntp-ha/actions/workflows/local-only.yml)
[![IoT class](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FVideobarista%2Fteltonika-ntp-ha%2Fmain%2Fcustom_components%2Fteltonika_ntp%2Fmanifest.json&query=%24.iot_class&label=IoT%20class&color=41BDF5)](#local-only)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code style: Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Release](https://img.shields.io/github/v/release/Videobarista/teltonika-ntp-ha?display_name=tag)](https://github.com/Videobarista/teltonika-ntp-ha/releases)

<!-- ha-marketplace:exclude-start -->

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Videobarista&repository=teltonika-ntp-ha&category=integration)

<!-- ha-marketplace:exclude-end -->

Monitor a Teltonika GNSS-disciplined NTP server, such as the **NTP001**, from Home
Assistant: is it serving time, is it synchronized, and how far does its clock sit from
your Home Assistant host.

## Use cases

- **Know your time source is healthy.** A dashboard tile or a notification tells you when
  the NTP server stops answering, loses GPS or falls out of sync, before cameras, media
  servers, playout systems or logs on your network start to drift.
- **Watch holdover.** When the GPS antenna loses the sky, see how long ago GPS last set the
  clock and how large the worst-case error has grown.
- **Spot a drifting Home Assistant host.** The offset sensor shows how far the clock of the
  Home Assistant host sits from the GPS-disciplined server.
- **Keep a history.** Stratum, offset and maximum error are recorded like any other sensor,
  so you can see after the fact when and how long the server was off.

## Why not the built-in Teltonika integration?

Home Assistant core ships a [Teltonika](https://www.home-assistant.io/integrations/teltonika/)
integration for RutOS routers. It only monitors cellular modems, so on a device without a
modem, such as the NTP001, setup fails with `Service does not exist in device` and keeps
retrying (and logging in) every few seconds. This integration is written for the NTP
servers instead and leaves routers to the core integration.

## Supported devices

| Device | Status |
| --- | --- |
| Teltonika **NTP001** | Tested |
| Other Teltonika NTP servers (model name starting with `NTP`) on RutOS firmware with the REST API (`/api`) | Expected to work, not tested |
| Teltonika routers (RUT, RUTX, TRB and others) | Not supported: use the core [Teltonika](https://www.home-assistant.io/integrations/teltonika/) integration |

DHCP discovery only offers devices whose model starts with `NTP`, so it does not compete
with the core integration for routers.

## Supported functions

The integration is read-only: it monitors the device and changes nothing on it.

### Entities

| Entity | Type | Description |
| --- | --- | --- |
| Synchronization | Sensor (enum) | `synchronized`, `unsynchronized`, `rate_limited` or `no_response` |
| Stratum | Sensor | 1 when the server is locked to GNSS |
| Reference | Sensor | Time source, for example `GPS` |
| Last GPS sync | Sensor (timestamp) | When GPS last set the server clock (normally every ~16 s) |
| Maximum error | Sensor (ms) | Worst-case error of the server clock; grows while GPS is lost |
| Offset | Sensor (ms) | Server clock minus the Home Assistant host clock |
| Round-trip delay | Sensor (ms, diagnostic, disabled by default) | Network round trip of the NTP query |
| Root dispersion | Sensor (ms, diagnostic, disabled by default) | Error estimate the server reports for its own time (already part of Maximum error) |
| NTP service | Binary sensor (connectivity) | The server answers NTP requests |
| Time sync | Binary sensor (problem) | On when the server is not confirmed synchronized |

To use a disabled sensor, open it under **Settings → Devices & services → Entities** and
choose **Enable**.

### Device, repairs and diagnostics

- **Device**: model, serial number, hardware revision, firmware version and MAC addresses,
  read from the RutOS API, with a link to the device's WebUI.
- **Repairs**: an issue when the device presents another TLS certificate than the pinned
  one, and a warning while the connection uses plain HTTP (see [Security](#security)).
- **Diagnostics**: **Download diagnostics** on the device page gives the device status and
  the last NTP reply, with credentials, addresses, serial number and MAC addresses removed.

## Data updates

- **NTP status** comes straight from the NTP service: once per minute the integration sends
  a single SNTP request (UDP 123) and reads leap indicator, stratum, reference and timing
  from the reply. That is the same view every other client on your network gets.
- **Device information** (model, serial number, firmware) comes from the RutOS REST API
  (`/api`). It is read once when the integration starts, so the device log does not fill
  up with logins. While the NTP service answers, the API is not used at all. The API
  session is closed again when the integration unloads and when Home Assistant stops.
- **Availability.** When the NTP service does not answer, the integration checks the
  device's public API status (no login). Device up, NTP silent: **NTP service** turns off,
  **Synchronization** shows **No response** and the sensors with values from the NTP reply
  become unavailable. Device gone: every entity becomes unavailable, and the log gets one
  message when it goes and one when it is back.
- There is no manual refresh interval setting; use the `homeassistant.update_entity`
  action if you want an extra query.

### About rate limiting

ntpd on the NTP001 rate limits clients that ask too often and then answers with a
"kiss-o'-death" `RATE` packet. One query per minute is far below that limit, but if the
Home Assistant host also uses this server as its own time source, and something else on
the same IP address sends bursts (`sntp`, `ntpdate`), the server may answer `RATE` for a
while. The Synchronization sensor then shows **Rate limited**, which says nothing bad about
the server itself, and the integration waits longer between queries (up to 15 minutes)
until the server answers normally again.

## Holdover monitoring

When the NTP001 loses GPS (a disconnected antenna, snow on it, a blocked view of the sky), it
keeps serving time from its own crystal. That is called holdover. Two sensors show it:

- **Last GPS sync** stops moving. It is the reference timestamp from the NTP reply: the
  moment GPS last set the server clock. While GPS is fine it updates every ~16 seconds.
- **Maximum error** starts climbing. It is the NTP root distance (RFC 5905): half the root
  delay plus the root dispersion, plus 15 µs for every second since the last GPS update,
  the drift NTP allows an undisciplined clock. One hour without GPS adds 54 ms.

Maximum error is an upper bound, not a measurement: the real drift is usually much smaller,
but without GPS there is nothing to measure it against. Weather barely matters for GPS
timing, so do not expect these values to follow the forecast.

The **Offset** sensor compares the server with the Home Assistant host, so it mostly shows
how well the Home Assistant host keeps time and how symmetric the network path is.

## Examples

### Notify when GPS is lost

```yaml
alias: NTP server lost GPS
triggers:
  - trigger: template
    value_template: >-
      {{ states('sensor.ntp001_last_gps_sync') not in ['unknown', 'unavailable']
         and now() - as_datetime(states('sensor.ntp001_last_gps_sync'))
             > timedelta(minutes=5) }}
actions:
  - action: notify.notify
    data:
      title: NTP server in holdover
      message: >-
        No GPS update since
        {{ as_local(as_datetime(states('sensor.ntp001_last_gps_sync'))).strftime('%H:%M') }}.
        Maximum error is now {{ states('sensor.ntp001_maximum_error') }} ms.
```

### Notify when the NTP server stops serving time

```yaml
alias: NTP server problem
triggers:
  - trigger: state
    entity_id: binary_sensor.ntp001_time_sync
    to: "on"
    for:
      minutes: 5
actions:
  - action: notify.notify
    data:
      title: NTP server problem
      message: >-
        The NTP server reports
        {{ states('sensor.ntp001_synchronization') }} for 5 minutes.
```

### Dashboard card

```yaml
type: entities
title: Time server
entities:
  - entity: sensor.ntp001_synchronization
  - entity: sensor.ntp001_stratum
  - entity: sensor.ntp001_last_gps_sync
  - entity: sensor.ntp001_maximum_error
  - entity: sensor.ntp001_offset
```

Adjust the entity IDs if your device has another name.

## Known limitations

- GNSS details (fix, satellites, position) are not available: the RutOS API on the NTP001
  does not expose a GPS or GNSS service, and the integration does not read the WebUI.
  Synchronization, stratum and reference already show whether the server is locked to
  GNSS.
- Model, serial number and firmware version are read once when the integration starts. After
  a firmware update the device page shows the new version after a restart of Home Assistant
  or a reload of the integration.
- Offset compares the server with the Home Assistant host, not with true time.
- While the server answers with a kiss-o'-death code (`RATE`, `DENY`, `RSTR`), the reply
  holds no timing values, so those sensors show unknown until a normal reply arrives.
- DHCP discovery needs the device to get its address over DHCP on the same network as Home
  Assistant. With a static address set on the device itself, or with Home Assistant on
  another VLAN, add the device by hand.
- The integration is read-only: it cannot change NTP, GPS or network settings.

<!-- ha-marketplace:exclude-start -->

## Installation

### HACS (custom repository)

1. Open HACS, go to **Integrations**, open the menu (three dots) and choose **Custom repositories**.
2. Add `https://github.com/Videobarista/teltonika-ntp-ha` with category **Integration**.
3. Install **Teltonika NTP Server** and restart Home Assistant.

Or use the "Open in HACS" button above.

### Manual

Copy `custom_components/teltonika_ntp` to the `custom_components` folder of your Home
Assistant configuration and restart.

<!-- ha-marketplace:exclude-end -->

## Configuration

The device is discovered through DHCP. You can also add it by hand: **Settings → Devices &
services → Add integration → Teltonika NTP Server**.

| Field | Description |
| --- | --- |
| Host | IP address or host name, optionally with a port. HTTPS is used; type `http://` in front only if the device has no HTTPS. |
| Username / Password | WebUI credentials. A dedicated read-only user is recommended. |
| Verify SSL certificate | Leave off for the default self-signed certificate: it is then pinned (see [Security](#security)). Turn on only if the device has a certificate from a trusted CA. |

Make sure **Enable NTP server** is on in the device's **Time** settings.

If the core Teltonika integration also discovered the device, ignore that discovery, or
remove its entry so it stops retrying.

There is no options menu. To change the address, the credentials or the certificate
setting later, open the integration and choose **Reconfigure**. When the device gets a new
address over DHCP, Home Assistant follows it on its own.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Setup says **Cannot connect** | Is the address right, and does `https://<address>` open the WebUI from your network? Use `http://` in front only if the device really has no HTTPS. |
| Setup says **Invalid username or password** | Log in to the WebUI with the same user. After repeated failed logins RutOS blocks the address for a while: wait a few minutes before trying again. |
| The device is not discovered | Is it on the same network as Home Assistant and does it get its address over DHCP? Otherwise add it by hand. |
| **NTP service** is off | Turn on **Enable NTP server** in the device's **Time** settings and allow UDP 123 from Home Assistant to the device. |
| **Synchronization** shows **Rate limited** | Something else on the Home Assistant host also queries the server in bursts. See [About rate limiting](#about-rate-limiting); the integration backs off by itself. |
| **Synchronization** shows **Not synchronized** | The server has no valid time source. Check the GPS antenna and its view of the sky in the device's WebUI. |
| A repair says the **certificate changed** | After a firmware reset or a new certificate: choose **Reconfigure** and enter the credentials again. If you did not change anything, check your network first. |
| Everything is unavailable | The device is off or unreachable. It comes back by itself when the device answers again. |

For more detail, turn on debug logging for the integration (**Enable debug logging** on
its page), reproduce the problem and turn it off again, or add this to
`configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.teltonika_ntp: debug
```

When you open an issue, attach the **diagnostics** file: it leaves out credentials and
addresses.

## Security

The device sits on your local network, and that network has to be safe in its own right.
On top of that, the integration does what it can on its side:

- **HTTPS only, no silent fallback.** The password is never sent over plain HTTP unless
  you typed an `http://` address yourself, and then Home Assistant shows a warning in
  **Settings → Repairs**.
- **Certificate pinning.** Teltonika devices use a self-signed certificate, which cannot
  be checked against a trusted authority. The integration stores the SHA-256 fingerprint
  of that certificate at setup (trust on first use, like SSH does) and afterwards talks
  only to that exact certificate. If another certificate shows up, it stops sending the
  password and raises an issue in **Settings → Repairs**. After a firmware reset or a new
  certificate on the device, choose **Reconfigure** on the integration to accept it.
  Reauthentication never re-pins.
- **Device data is untrusted.** Replies are limited to 1 MB, JSON types are checked,
  text is cleaned and shortened, tokens are checked before they go into a header, and
  redirects are not followed.
- **Gentle on the device.** One NTP packet per minute and no API polling. On a `RATE`,
  `DENY` or `RSTR` kiss-o'-death reply the interval doubles up to 15 minutes. A wrong
  password starts reauthentication instead of retrying (RutOS blocks addresses after
  repeated failed logins).
- **No listening ports.** The integration only makes outgoing connections; the UDP socket
  for each NTP query is closed right after the reply.
- **Privacy.** Passwords and tokens are never logged. Diagnostics leave out the username,
  password, address, certificate fingerprint, serial number and MAC addresses.
- **No extra packages.** The integration uses only what Home Assistant ships with.

### Local only

The integration only talks to your NTP server, never to the internet or any other
service. Two automated checks back the **Local only** badge:

- `scripts/check_local_only.py` (the badge's workflow) reads the manifest and the code:
  local IoT class, no cloud, webhook or MQTT, no extra Python packages, no listeners or
  webhooks, no private HTTP sessions or service calls, connections only from `api.py`
  (the RutOS API and the certificate check) and `ntp.py` (one UDP query to the device's
  NTP port), and no hard-coded internet addresses. Every address comes from your
  configuration.
- The tests run the real client against a fake device and record every HTTP request,
  TLS connection and NTP query during the config flow, setup, polling, a manual
  refresh, reauthentication and reconfiguration. All of them must go to the configured
  host: the API and certificate check to the configured port, NTP to port 123. Real
  network access is blocked in the tests, so anything else would fail.

The **IoT class** badge shows the class declared in the manifest (`local_polling`: the
integration polls the device over the local network).

This covers the integration itself; what Home Assistant does (for example its optional
analytics) is up to your Home Assistant settings.

### Network advice

What only the network can protect:

| Traffic | Advice |
| --- | --- |
| UDP 123 to the NTP server | Allow from every network segment that needs time. |
| TCP 443 to the NTP server | Allow from the Home Assistant host only. |
| TCP 80 to the NTP server | Block, and enforce HTTPS in the device's WebUI if it offers that. |
| SSH (22) and the web CLI (4200–4220) | Only from your admin computer, or switch them off. |
| From the NTP server | It needs no internet for GPS time. Block outgoing traffic unless you use Teltonika RMS or online firmware updates, and block it from reaching your other segments. |

Also: give the device a fixed address, switch off RMS (remote management) if you do not
use it, keep its firmware up to date, and use a dedicated read-only WebUI user for Home
Assistant. Home Assistant stores that password in its configuration and in backups, so
use encrypted backups.

NTP itself is unauthenticated: anyone who can intercept traffic could send clients a
wrong time, and a spoofed GPS signal looks like a valid one. Network separation (and NTP
authentication on the clients, which the NTP001 supports) is the protection there; the
integration can only report what the server says.

## Removal

1. Go to **Settings → Devices & services** and open **Teltonika NTP Server**.
2. Open the menu (three dots) next to the device entry and choose **Delete**.
3. To remove the files as well: in HACS, open **Teltonika NTP Server** and choose
   **Remove**, or delete `custom_components/teltonika_ntp` for a manual installation.
   Restart Home Assistant afterwards.

Nothing is changed on the device itself. If you created a dedicated WebUI user for Home
Assistant, you can delete it in the device's WebUI.

## Quality scale

**Aligned with the Home Assistant quality scale: Gold.**

This integration follows every rule of the Bronze, Silver and Gold tiers of the
[Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/),
or is exempt from it with a reason. Home Assistant only grades integrations that ship with
Home Assistant itself, so this is a self-assessment, not an official rating. The status
per rule is recorded in
[`quality_scale.yaml`](custom_components/teltonika_ntp/quality_scale.yaml). Highlights:

- Discovery through DHCP, including a new address for a known device.
- Reauthentication, reconfiguration and repair issues.
- Translated entity names, icons and error messages (English and Dutch).
- Entities become unavailable when the device is gone, logged once each way.
- Diagnostics with personal data removed.
- Tests for every flow and platform, with over 95% code coverage.

## Development

The tests use `pytest-homeassistant`, Home Assistant's own test package, pinned to the same
version as Home Assistant itself (see [`requirements_test.txt`](requirements_test.txt)). They
run on every push. To run them locally (Python 3.14.2 or newer):

```bash
pip install -r requirements_test.txt
pytest --cov --cov-report=term-missing
```

## Credits

The RutOS login and session handling follow the approach of
[teltasync](https://codeberg.org/dmho/teltasync) by Karl Beecken (Apache License 2.0), the
library behind the core Teltonika integration. It is reimplemented here with plain aiohttp,
so this integration has no extra requirements.

The URL handling and the structure of the config flow are based
on the [Home Assistant core Teltonika integration](https://github.com/home-assistant/core/tree/dev/homeassistant/components/teltonika)
(Apache License 2.0).

The Teltonika icons come from the
[home-assistant/brands](https://github.com/home-assistant/brands) repository. Teltonika is a
trademark of its owner; this project is not affiliated with Teltonika.

## License

[MIT](LICENSE)
