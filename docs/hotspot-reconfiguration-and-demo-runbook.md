# DIONA Hotspot Reconfiguration and Defense Demo Runbook

This runbook covers reconnecting the DIONA hub and two Raspberry Pi nodes to a
new phone hotspot, validating the existing TLS-based alert path, and preparing
a recorded defense demonstration. It uses DHCP addresses with a stable local
hostname; it does not configure static leases or require exposing PostgreSQL
to the network.

Use only equipment and networks you own or have written permission to test.
Keep attack simulations on an isolated lab network and target only the
designated test device. Do not use university production traffic without
written authorization.

## 1. Confirm what is actually deployed

Before changing addresses or recording:

- Confirm the hub is the Windows computer and identify the active PostgreSQL
  database and dashboard URL.
- Confirm each Pi's hostname, Snort binary/configuration, active rule file,
  alert-log path, capture interface, shipper location, and whether Snort and
  the shipper are started manually or as services.
- Confirm the rule file on each Pi is the one you intend to demonstrate.
  Do not assume the previous temporary ICMP rule or any earlier attack rules
  are still installed.
- Confirm whether the planned demonstration uses a real switch mirror/TAP.
  A phone hotspot alone does not demonstrate that a Pi can inspect other
  clients' traffic. If there is no verified mirror feed, describe the result
  as a controlled alert-pipeline demonstration, not SPAN monitoring.
- Record current evidence before changing configuration. Never include API
  keys, database passwords, Telegram tokens, private keys, or participant
  personal information in screenshots or video.

For a physical SPAN demonstration, obtain authorization for an isolated lab.
Connect the attacker and target to the approved lab switch ports, configure
the approved mirror destination to the sensor capture interface, and keep
the Pi management connection separate (for example, Wi-Fi). Verify the
interface and mirrored packets before claiming the sensor sees that traffic.
Do not assume a switch mirror destination can serve multiple sensors at once;
confirm the model/configuration and demonstrate each feed independently if
necessary.

## 2. Connect to the new hotspot and record DHCP addresses

1. Turn on the new hotspot and connect the Windows hub and both Pis to it.
   Keep the hotspot active for the whole setup, test, and recording session.
2. On Windows PowerShell, identify the IPv4 address on the hotspot's Wi-Fi
   adapter:

   ```powershell
   Get-NetIPAddress -AddressFamily IPv4 |
     Where-Object { $_.InterfaceAlias -match 'Wi-Fi' -and $_.IPAddress -notlike '169.254*' } |
     Select-Object InterfaceAlias, IPAddress, PrefixLength
   ```

   If more than one Wi-Fi adapter/address is shown, identify the one connected
   to this hotspot. Do not use a VPN, Ethernet, or unrelated adapter address.
3. On each Pi, identify the address assigned to its hotspot Wi-Fi interface:

   ```sh
   ip -4 addr show wlan0
   ip route
   ```

   Confirm `wlan0` is connected to the same hotspot subnet as the Windows
   address. Do not assume the previous DHCP addresses remain valid.
4. Record the current values privately:

   | Device | Current hotspot IPv4 |
   | --- | --- |
   | Windows hub | `<HUB_IP>` |
   | Pi 3B | `<PI3_IP>` |
   | Pi 4B | `<PI4_IP>` |

5. Test basic reachability between the Windows hub and each Pi. A failed ping
   may mean the hotspot blocks client-to-client traffic or ICMP; it does not
   by itself prove HTTPS is unavailable. Test TCP 5001 later as well.

If hotspot client isolation prevents connected devices from reaching one
another, stop here and use an approved lab router/switch or another network
that permits the required node-to-hub connections. Do not work around the
hotspot's isolation controls.

## 3. Keep the stable TLS hostname and update name resolution

The configured certificate is intended to identify the hub as `diona-hub`.
Use `https://diona-hub:5001` consistently so a DHCP address change does not
require a new certificate. This requires mapping `diona-hub` to the hub's
current hotspot address on the Windows computer and both Pis.

### Windows hosts file

Open Notepad as Administrator and edit:

```text
C:\Windows\System32\drivers\etc\hosts
```

Remove or update any old `diona-hub` line, then add exactly one current
mapping:

```text
<HUB_IP> diona-hub
```

Save the file. Verify that Windows resolves the hostname to the current hub
address:

```powershell
ping -4 -n 1 diona-hub
```

The ping reply itself is not required; check the displayed resolved address is
`<HUB_IP>`.

### Pi hosts files

On each Pi, edit `/etc/hosts` with an administrator editor. Replace any stale
`diona-hub` mapping with:

```text
<HUB_IP> diona-hub
```

Verify on each Pi:

```sh
getent hosts diona-hub
```

It must show the current Windows hub address. Do not add a hosts mapping for
the Pi addresses on the hub unless the application specifically requires it.

## 4. Update the hub and dashboard configuration

1. In `diona-hub/.env`, set `DIONA_HOST` to the Windows hub's current hotspot
   IPv4 address and keep TLS enabled:

   ```dotenv
   DIONA_HOST=<HUB_IP>
   TLS_ENABLED=true
   ```

   Preserve the existing secret key, node API key, database URL, and other
   settings. Never paste secrets into chat, a report, or a recording.
2. Keep the React/Vite proxy target in `diona-dashboard/.env.local` on the
   stable TLS name:

   ```dotenv
   DIONA_HUB_URL=https://diona-hub:5001
   ```

   Keep the configured CA path unchanged if the same CA is still in use.
   Restart the hub and Vite process after configuration changes.
3. In Windows Defender Firewall, inspect the existing rule named
   `DIONA Hub HTTPS from Pi Nodes`. Update its local address to `<HUB_IP>` and
   restrict its remote addresses to the current Pi management addresses
   (`<PI3_IP>` and `<PI4_IP>`). Keep it limited to inbound TCP port 5001 and
   the intended network profile. Do not create a broad allow rule or open
   PostgreSQL port 5432 to the hotspot.
4. If the named firewall rule is missing or its settings do not match, inspect
   the existing policy before changing it. Do not guess at a replacement rule.
5. Confirm the certificate SAN includes `DNS:diona-hub`. If the existing
   certificate and CA are valid and that DNS SAN is present, changing a DHCP
   address does not require regenerating certificates. Do not regenerate the
   CA or replace keys as a routine response to a hotspot change.

## 5. Update each Pi and restart services

On each Pi, update the private `config.json` beside `diona_shipper.py`:

```json
{
  "hub_ip": "https://diona-hub:5001",
  "node_name": "<UNIQUE_NODE_NAME>",
  "api_key": "<EXISTING_NODE_API_KEY>",
  "ca_cert": "<EXISTING_CA_CERT_PATH>"
}
```

Retain the actual key and CA file locally; the angle-bracket examples are
placeholders, not literal values. Do not disable certificate verification and
do not copy `ca.key` or `server.key` to a Pi.

Restart in this order:

1. Ensure the Windows hub is configured for `<HUB_IP>`, then start it with its
   existing project environment and confirm its startup output says HTTPS on
   `<HUB_IP>:5001`.
2. Start the dashboard/Vite process on the hub workstation and open the
   configured local dashboard URL.
3. On each Pi, confirm the `diona-hub` hosts mapping and CA path, then start
   the shipper.
4. Start Snort on each Pi using that node's verified rules, configuration,
   and intended capture interface.
5. Since the shipper begins at the end of the alert log on first open, start
   it before creating any demonstration traffic. Generate only a new,
   authorized test event after the shipper is ready.

If Snort or the shipper is managed by systemd on a Pi, use the actual service
names installed there and inspect their status/logs. Do not assume a service
name or install a second competing instance.

## 6. Verify TLS and the two-node path before testing

From Windows, test that the hub listens on the expected port:

```powershell
Test-NetConnection -ComputerName <HUB_IP> -Port 5001
```

From each Pi, verify hostname resolution and certificate-validated HTTPS.
Use the real CA path on that Pi:

```sh
getent hosts diona-hub
curl --cacert <CA_CERT_PATH> -i https://diona-hub:5001/api/nodes
```

Do not use `curl -k` or disable TLS verification. An HTTP `401` from a
protected route can still show that the TLS handshake and route were reached;
it is not proof of node authentication or alert ingestion.

Then verify all of the following before recording:

- Both uniquely named Pi nodes appear online in the dashboard.
- Each Pi's shipper log shows successful heartbeat activity.
- Snort is running on the intended interface and its active rule file passes
  the configuration validation command for that Pi.
- A new, harmless test event from each node produces a raw JSON record, a
  shipper-forward record, a database/dashboard record, and a Telegram message
  if Telegram is enabled.
- The source, destination, node name, rule/signature, and timestamp agree
  across the available records.

Do not use old seeded/demo dashboard rows as evidence of a live test.

The Alert log polls the hub and displays 20 records per page, ordered by event
timestamp. DIONA currently stores individual Snort alert matches; it does not
group repeated matches into one incident. Count a bounded attack run as one
test session, even if its threshold rule produces multiple alert rows.

The shipper and hub normalize new event timestamps to UTC before persistence.
In the Desktop database, the verified pre-fix batch of alert IDs 174–199 was
corrected by eight hours after a full database backup. Other older records were
left unchanged and may still have inaccurate displayed times; do not use them
as timing evidence unless independently verified. New post-fix records and the
corrected batch now sort by event time, newest first.

## 7. Prepare a defensible live demonstration

### Before recording

- Get approval for the test environment and write down which devices are
  attacker, target, sensors, and hub. Use only a lab network and targets you
  control.
- Choose two attack-vector demonstrations only from rules that are actually
  installed, validated, and visible in the raw logs. Previously discussed
  examples were a low-rate Nmap TCP connect scan to the Pi test target and a
  manual FTP failed-login threshold test with a temporary disposable account.
  The FTP test was manual, not Hydra. Do not claim a vector worked unless the
  current live run produces matching evidence.
- The previous FTP service was stopped, its autostart disabled, and the test
  account locked. Do not present FTP as ready until it has been safely
  reconfigured for the isolated lab and then shut down again afterward.
- If an isolated lab or verified SPAN feed is unavailable, do not claim a
  physical SPAN demonstration. Show the real controlled alert pipeline and
  explicitly state its limitation.
- Synchronize system clocks before collecting latency measurements. Record
  each endpoint's time zone and synchronization state. If clocks are not
  synchronized, do not calculate end-to-end latency from their timestamps.
- Prepare an evidence folder outside the source repository with access
  restricted to the researchers.
- Set up screen recording at 1080p and a readable terminal font. Use a second
  camera for physical Pis/switch only if it can show cable/interface labels
  without revealing credentials or unrelated people.
- Close private chats, email, password managers, token/configuration windows,
  and notifications. Use a clean browser session with no secrets visible.

### Suggested video sequence

1. **Opening and scope:** identify the project, date, and controlled lab. State
   that tests are authorized, identify which results are live, and avoid
   claiming campus production monitoring.
2. **Physical topology:** show both Pi nodes, hub, target/attacker roles, and
   cabling. If using a Catalyst SPAN setup, show the approved mirror source
   and destination configuration with sensitive network details redacted.
   Identify the separate management link.
3. **TLS evidence:** show the Pi hostname resolving to the current hub address
   and a CA-verified HTTPS request. Do not show private keys or API keys.
4. **Baseline:** show both nodes online, then generate a small benign control
   activity and show that the specific alert rule does not fire, if that
   control was defined in advance.
5. **Attack demonstration one:** show the operator/attacker role, the exact
   isolated target, and the bounded test being initiated. Then show the
   matching Snort raw JSON event, shipper forward record, dashboard alert,
   and Telegram notification.
6. **Attack demonstration two:** repeat the same evidence chain for the
   second validated vector. If the test depends on FTP, visibly state that
   it is a manual test and use only a disposable lab account.
7. **Two-node operation:** show the unique node names and heartbeat/online
   status for both Pi sensors. If both nodes did not independently produce
   the demonstrated alert, do not imply that they did.
8. **Evidence and limits:** show the evidence filenames, alert record
   timestamps, and database export completion. State what was and was not
   tested (for example, no long-term uptime or generalized detection rate).
9. **Close and cleanup:** stop test traffic, stop the temporary FTP service if
   used, lock/remove the disposable account as appropriate, stop capture
   processes, and confirm the test setup is left safe.

Use continuous screen capture for each test chain where practical. If editing
several clips together, preserve the original recordings and label edits or
transitions so the panel can distinguish live activity from narration or
inserted evidence.

## 8. Required defense evidence checklist

Save the following contemporaneously for the actual demonstration:

- [ ] Exact Snort configuration and rules files used on each node, with node
      name, interface, and rule revision recorded.
- [ ] Raw `alert_json` or `alert_fast` output from each node, copied before
      rotation/cleanup.
- [ ] Attacker/benign test description, tool/version, target, start/end time,
      and output. Include a script or PCAP only if that exact artifact was
      genuinely used; do not create or label a synthetic file as observed
      traffic.
- [ ] Sensor-side event timestamps and hub-side receipt/storage timestamps,
      with time-zone and clock-sync state. Report the exact interval measured
      and the endpoints; do not call it Telegram end-to-end latency unless
      that endpoint was timestamped.
- [ ] Dashboard screenshots or recording showing node names and matching
      alert details.
- [ ] Telegram screenshot/message for the same alert, with bot secrets and
      unrelated personal data hidden.
- [ ] Database export from the active database. Confirm which database is in
      use before exporting; protect the export because it may contain account
      hashes, addresses, and alert data.
- [ ] Actual photos of the physical nodes and authorized switch/test topology.
- [ ] TLS evidence: public CA certificate, server certificate SAN details,
      CA-verified client request, and the fact the private keys were not
      distributed. Never include the private keys.
- [ ] Original video files and a short evidence index mapping each claim to
      its log, screenshot, or export.

For a PostgreSQL deployment, use `pg_dump` from the hub host and the actual
database role/name configured for the running application. Keep the password
out of the command line and use the prompt:

```powershell
$dbRole = 'diona'      # Replace with the configured database role.
$dbName = 'diona_hub'  # Replace with the configured database name.
$dump = Join-Path $env:USERPROFILE ("Documents\DIONA-Evidence\diona-demo-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".dump")
& 'C:\Program Files\PostgreSQL\18\bin\pg_dump.exe' -h 127.0.0.1 -p 5432 -U $dbRole -W -Fc -f $dump $dbName
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE" }
Get-Item $dump | Select-Object FullName, Length, LastWriteTime
```

Set `$dbRole` and `$dbName` to the actual non-secret role and database name
configured for the running application before running. Create the evidence
directory first if it does not exist.
If the active database is SQLite, make a consistent backup using an approved
SQLite backup method instead; do not export a different or demo database.

## 9. Reconnect checklist for future hotspot changes

When DHCP addresses change again, repeat only the applicable steps:

1. Connect the hub and both Pis to the new hotspot; record their current IPs.
2. Confirm all devices share a subnet and can reach the hub on required TCP
   port 5001.
3. Update the `diona-hub` hosts mapping on Windows and both Pis.
4. Update `DIONA_HOST` to the hub's new IPv4 address.
5. Update the existing narrow firewall rule's local hub address and remote Pi
   addresses.
6. Keep the dashboard and Pi URLs set to `https://diona-hub:5001`; keep the
   existing CA certificate if its trust chain and SAN are valid.
7. Restart the hub, dashboard, shippers, and Snort in the documented order.
8. Verify CA-validated HTTPS and both node heartbeats before generating any
   test traffic.

Never solve a DHCP change by disabling TLS verification, opening the database
port, exposing the API to every network, or copying private keys to a Pi.
