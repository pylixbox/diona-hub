# Appendix C — User Manual

This manual describes the DIONA deployment with two Raspberry Pi observer
nodes, a Flask hub, PostgreSQL 18.7, a React dashboard, and Telegram alert
delivery. The deployed database version and node paths are environment-specific;
replace example hostnames, addresses, usernames, and file paths with the values
configured at your site.

## C.1 System Overview and Access

DIONA has five operational components:

| Component | Purpose |
| --- | --- |
| Two Raspberry Pi observer nodes | Snort 3 inspects mirrored traffic, writes JSON alerts, and the DIONA shipper forwards alerts and heartbeats. |
| Flask hub | Authenticates node submissions, provides dashboard APIs, and sends alert notifications. |
| PostgreSQL 18.7 | Stores alerts, observer-node state, users, and settings in the evaluated deployment. |
| React dashboard | Presents overview metrics, alerts, node health, threat trends, and settings. |
| Telegram | Delivers best-effort alert notifications to the configured chat. |

The hub reads its database URL from `DATABASE_URL`. SQLite is the default for
local development and single-machine demonstrations; it is not an automatic
failover database. The evaluated PostgreSQL deployment must remain bound to
loopback and must not be exposed to the network.

Use the dashboard URL supplied by the deployment administrator. In the
repository's local development setup, the React/Vite dashboard runs at
`http://127.0.0.1:5173` on the hub workstation and proxies API requests to the
HTTPS Flask hub at `https://<hub-host>:5001`. Port 5001 is the API, not the
React page. The Vite development server is bound to loopback; remote dashboard
access requires a separately configured web host or reverse proxy.

Sign in with the administrative credentials supplied by the system
administrator. The implemented account role is **IT Expert**. This iteration
does not provide a separate read-only viewer role or incident acknowledgement.

The dashboard pages provide the following functions:

- **Overview:** alert totals, severity and attack-type trends, top sources,
  recent alerts, and observer-node status.
- **Alerts:** paginated alert records with source and target addresses,
  classification, severity, and timestamp. Filter by severity or search by
  detection/attack type; export the current filtered results to CSV.
- **Nodes:** node address, location, alert count, last heartbeat, and online
  state. The state is derived from heartbeat age. The default stale threshold
  is five minutes.
- **Threat analysis:** select a 7-, 14-, or 30-day range and review trends by
  severity, attack type, and top source addresses. The current view does not
  provide a free-text source-address search.
- **Settings:** configure Telegram bot credentials and send a test alert.

Overview, Alerts, Nodes, and Threat analysis poll for updates every three
seconds. Settings refreshes when opened or after a setting is saved.

## C.2 Administrator Manual

### Sign in and review alerts

1. Open the dashboard URL supplied by the administrator.
2. Enter the assigned username and password.
3. Use **Overview** for current activity, **Alerts** for individual records,
   **Nodes** for sensor health, and **Threat analysis** for longer time ranges.
4. Sign out when finished, especially on a shared workstation.

The alert log supports severity filters and detection-name search. Opening an
alert displays its details and suggested response, but there is no
acknowledgement or case-management workflow.

### Create or reset an administrator password

Run the Flask CLI from the `diona-hub` directory, using the project's Python
environment. The command prompts for a password without echoing it. It creates
the account if it does not exist, or resets its password if it does.

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py set-admin-password --username admin
```

Replace `admin` with the account's actual username. Do not place passwords in
commands, source files, screenshots, or the manuscript. There is no separate
viewer role in this release.

### Configure Telegram notifications

1. Open **Settings** in the dashboard.
2. Enter the Telegram bot token and chat ID. Create the bot with
   `@BotFather`; message the bot once before using the chat ID.
3. Select **Save**. Saved values take effect immediately and are shown only as
   masked previews.
4. Select **Send test alert** and confirm that the Telegram chat receives it.

Leave a field blank to keep its currently saved value. Treat the bot token as a
secret and do not include it in a report or public repository.

## C.3 Database Maintenance Manual

The evaluated hub uses PostgreSQL 18.7. Confirm the configured database name,
role, and backup location with the database administrator before running
maintenance. The provisioning script in the repository is for Debian-family
systems and installs the distribution's PostgreSQL package; it does not pin
version 18.7.

### Back up the database

Run `pg_dump` on the hub host because PostgreSQL is bound to loopback. The `-W`
option prompts for the database password. Store the backup outside the source
repository and restrict access to it.

```sh
pg_dump -h 127.0.0.1 -p 5432 -U diona -W \
  --format=custom \
  --file="diona_hub_YYYYMMDD.dump" \
  diona_hub
```

Replace the role, database name, and date with the deployed values. Record the
backup date and verify that the output file is non-empty.

### Verify a restore

Restore to a separate, empty test database before relying on a backup. Create
the test database with an authorized PostgreSQL administrator, then restore:

```sh
pg_restore -h 127.0.0.1 -p 5432 -U <db-admin> -W \
  --no-owner \
  --dbname=diona_hub_restore \
  "diona_hub_YYYYMMDD.dump"
```

Replace `<db-admin>` and `YYYYMMDD` with the actual administrator role and
backup date; do not type the angle brackets. Confirm that the restored tables
and representative alert/node records are present before considering the
backup verified. Do not restore over the live database without an approved
maintenance window and a separate current backup.

### Retention and reset cautions

Prune aged alert records only according to the retention period in Table 3-17.
The application does not implement an automatic retention job; schedule and
document any approved pruning process separately. Export records first if the
retention policy requires an audit copy.

`reset_db.py` drops and recreates all DIONA tables in the configured PostgreSQL
database. It is destructive and is not a backup or restore utility. Use it
only for an approved test/demo reset, never as routine maintenance.

SQLite is available by manually changing `DATABASE_URL` for local development.
Switching databases is an administrator-managed reconfiguration; the system
does not fail over automatically.

## C.4 Observer Node Operation

Each observer runs Snort 3 and the DIONA shipper. The shipper reads new entries
from `/var/log/snort/alert_json.txt`, sends alerts to `/api/alerts`, and sends
a heartbeat to `/api/nodes/heartbeat` every 20 seconds. On first start, it
begins at the end of the alert log; it does not replay older entries.

### Node configuration

Keep a private `config.json` beside `diona_shipper.py`. Use the CA certificate
to verify the hub certificate; do not copy the hub's private keys to a Pi.

```json
{
  "hub_ip": "https://diona-hub:5001",
  "node_name": "diona-pi-01",
  "api_key": "<same value as the hub's NODE_API_KEY>",
  "ca_cert": "/path/to/ca.crt"
}
```

The `hub_ip` hostname must resolve to the hub and match a name in the hub
certificate's Subject Alternative Name (SAN). Use a node-specific name and
certificate path on each Pi. Restrict access to `config.json`; it contains the
node API key.

### Validate and start Snort

The observed Pi 4B configuration uses Snort 3.13.2.0, interface `wlan0`,
`/usr/local/etc/snort/snort.lua`, and the four custom rules in
`/home/diona4/diona_test.rules`. Check the interface and paths on each node
before using this example.

Validate the configuration and rule file:

```sh
sudo /usr/local/bin/snort \
  -c /usr/local/etc/snort/snort.lua \
  -R /home/diona4/diona_test.rules \
  -T
```

The evaluated configuration reported 223 rules and zero warnings. To start
capture with JSON alerts, run the deployment command in the observer node's
service/runbook. The observed command line is:

```sh
sudo /usr/local/bin/snort \
  -c /usr/local/etc/snort/snort.lua \
  -R /home/diona4/diona_test.rules \
  -i wlan0 \
  -A alert_json \
  -l /var/log/snort \
  --lua 'alert_json = { file = true, fields = "timestamp src_addr dst_addr msg priority rule action proto" }'
```

This is the command observed on the Pi; adapt the interface and paths on the
second node. Snort's `alert` rules log matches and do not drop traffic.

### Start the shipper

In a second terminal, move to the directory containing the shipper and its
`config.json`, then start it:

```sh
python3 diona_shipper.py
```

Keep the process running. The node should appear online after its heartbeat
reaches the hub. Stop a foreground shipper with **Ctrl+C**. Restart Snort and
the shipper after a planned node reboot unless a service manager has been
configured for them.

## C.5 Installation Guide

### Hub prerequisites

- Python version compatible with the pinned packages in
  [`requirements.txt`](../diona-hub/requirements.txt).
- PostgreSQL 18.7 for the evaluated deployment, configured to listen only on
  loopback.
- Node.js and npm for the local React/Vite dashboard.
- OpenSSL and Bash (Git Bash may be used on Windows) for the certificate
  generation script.
- A stable hub hostname or IP address that the observer nodes can resolve and
  that can be included in the hub certificate SAN.

### Install the Flask hub

1. Obtain the project repository and open PowerShell in `diona-hub`.
2. Create a Python environment and install the pinned requirements:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Install PostgreSQL 18.7 and create a login role named `diona` and a database
   named `diona_hub` owned by that role. On Windows, use pgAdmin or connect to
   the local server with `psql`; set the role password through the
   administration tool's secure password prompt. Keep PostgreSQL bound to
   loopback and do not open TCP port 5432 to the Pi network.
4. Create a private `.env` file in `diona-hub` and set the deployment values:

   ```dotenv
   SECRET_KEY=<long-random-secret>
   DATABASE_URL=postgresql://diona:<url-encoded-password>@localhost:5432/diona_hub
   NODE_API_KEY=<shared-random-node-key>
   DIONA_HOST=<hub-hostname-or-IP>
   TLS_ENABLED=true
   NODE_STALE_MINUTES=5
   TELEGRAM_BOT_TOKEN=
   TELEGRAM_CHAT_ID=
   ```

   URL-encode special characters in the database password. Keep `.env`
   private; never commit it.
5. From `diona-hub`, generate a certificate whose SAN contains the exact
   hostname or IP the Pi nodes will use:

   ```sh
   bash generate_certs.sh <hub-hostname-or-IP>
   ```

   The script refuses to overwrite existing certificate files. Back up
   private keys securely; distribute only `ca.crt` to observer nodes.
6. Start the hub:

   ```powershell
   .\.venv\Scripts\python.exe run.py
   ```

   With `TLS_ENABLED=true`, the hub requires the certificate and key in
   `diona-hub/certs/` and listens on HTTPS port 5001. It refuses to bind to a
   non-loopback address without TLS. The application creates missing tables
   on startup. `python run.py` uses Flask's built-in server; this describes the
   capstone testbed, not a public Internet production deployment.
7. Create or reset the administrator account using the hidden password prompt:

   ```powershell
   .\.venv\Scripts\python.exe -m flask --app run.py set-admin-password --username admin
   ```

### Install the React dashboard

The repository's Vite configuration serves the dashboard on the hub
workstation's loopback interface. In another terminal:

```powershell
cd ..\diona-dashboard
npm install
```

Create `diona-dashboard/.env.local` and set the HTTPS hub URL and CA path:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:5173
DIONA_HUB_URL=https://<hub-hostname-or-IP>:5001
DIONA_CA_CERT_PATH=..\diona-hub\certs\ca.crt
```

Then start the local dashboard:

```powershell
npm run dev
```

Open `http://127.0.0.1:5173` on that workstation. The current Vite server is
not configured for remote LAN access. Hosting the dashboard for remote
operators requires a separately configured static web server or reverse
proxy.

### Install each observer node

1. Install Snort 3 and verify the actual Snort binary, configuration, rules
   file, and capture interface on that Pi. The evaluated Pi 4B uses the paths
   listed in C.4; do not assume the second Pi has identical paths.
2. Copy `diona_shipper.py` and the public `ca.crt` to the node. Do not copy
   `ca.key` or `server.key`.
3. Create a private `config.json` beside the shipper. Set the hub HTTPS URL,
   unique node name, shared `NODE_API_KEY`, and CA certificate path.
4. Run the Snort validation command in C.4, then start Snort and the shipper.
5. Confirm the node appears online in the dashboard and that a test alert is
   stored and delivered as expected.

The repository's `setup_db.sh` is a Debian/Ubuntu/Raspberry Pi OS provisioning
script and does not install a pinned PostgreSQL 18.7 release. Use it only on a
supported Debian-family database host; for the evaluated Windows hub, provision
PostgreSQL with the approved Windows PostgreSQL administration tools.

## C.6 Troubleshooting

| Symptom | Check | Remedy |
| --- | --- | --- |
| Node shows offline | Is the shipper running, and has the heartbeat reached the hub within the stale threshold? | Restart the shipper; verify `hub_ip`, DNS/IP reachability, CA certificate, and matching `NODE_API_KEY`. Allow up to `NODE_STALE_MINUTES` for status to reflect a missed heartbeat. |
| Alerts are absent | Is Snort writing `/var/log/snort/alert_json.txt`? Is the configured interface correct? | Validate Snort with `-T`, check the rule path and capture interface, then confirm the shipper is tailing the same log path. |
| Node submission returns HTTP 401 | Does the `Authorization: Bearer` key match the hub's `NODE_API_KEY`? | Correct the node's private `config.json` or hub environment, then restart the affected process. |
| Dashboard returns HTTP 401 | Is the operator logged in, or has the session expired? | Sign in again. Dashboard endpoints use a browser login session; node APIs use the Bearer key. |
| TLS certificate verification fails | Does the node trust the correct CA, and does the requested hub hostname/IP match the certificate SAN? | Install the correct `ca.crt` on the node and regenerate/re-distribute the certificate if the SAN is wrong. Do not disable certificate verification. |
| Dashboard cannot reach the hub | Is `DIONA_HUB_URL` correct, and is the Vite CA path valid? | Check `diona-dashboard/.env.local`, restart Vite after edits, and confirm the hub is listening on HTTPS port 5001. |
| No Telegram message arrives | Are the bot token and chat ID configured? Has the bot been started in that chat? | Check Settings, save corrected values, and use **Send test alert**. |
| Hub reports database errors | Is PostgreSQL running on loopback, and does `DATABASE_URL` name the correct database and role? | Verify the PostgreSQL service, role, database, and URL-encoded password. Keep PostgreSQL port 5432 private. |

The repository does not define an `/api/health` endpoint. To test TLS and API
reachability from an observer node, use the CA certificate and a protected
dashboard route:

```sh
curl --cacert /home/diona4/ca.crt -i https://<hub-hostname-or-IP>:5001/api/nodes
```

Without a dashboard login cookie, an HTTP 401 response is expected; it still
confirms that TLS verification and the API route were reached.
