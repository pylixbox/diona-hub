# DIONA Desktop-to-Laptop Workspace Transfer Guide

## Purpose and machine roles

This guide covers copying the DIONA project workspace from the Desktop PC to
the Laptop while keeping the **Desktop PC as the live demo hub and recording
machine**.

Copying the source folder does not migrate the running system. In the intended
arrangement:

| Machine | Role |
| --- | --- |
| Desktop PC | Runs the live DIONA hub, database, and dashboard during the demo; records the video; remains the address used by the Pi shippers. |
| Laptop | Holds a working copy for reviewing or editing source, documentation, and thesis materials. Do not start a second live hub there unless you deliberately perform the optional host migration described below. |
| Pi 3B and Pi 4B | Continue to send heartbeats and alerts to the Desktop hub over the configured hotspot network. |

If only the project files are copied, the Pi IP configuration, Desktop
`DIONA_HOST`, firewall rule, TLS certificate, and PostgreSQL instance should
not change. The demo video must show the live system running on the Desktop,
not screenshots from a separate Laptop instance.

## 1. Prepare the Desktop before copying

1. Leave the existing Desktop project folder in place. **Copy**, do not cut or
   move it. This keeps the known-good demo workspace available.
2. Close editors and stop any file operations that could be changing the
   workspace while it is copied.
3. Check that the intended source folder is the DIONA project root (the folder
   containing `.git`, `diona-hub`, `diona-dashboard`, `docs`, and
   `DIONA.code-workspace`).
4. Record the current repository state in PowerShell:

   ```powershell
   git -C C:\Users\Pybox\Downloads\DIONA status --short
   git -C C:\Users\Pybox\Downloads\DIONA --no-pager log -1 --oneline
   ```

   Preserve and transfer any untracked thesis/manual/evidence files that you
   need. A Git clone or checkout alone will **not** copy untracked files.
5. Keep the Desktop demo environment and its private runtime data on the
   Desktop. Do not copy secrets to the Laptop merely to edit source or
   documentation.

## 2. Choose a safe transfer method

Use an encrypted USB drive (for example, BitLocker To Go) or another
organization-approved encrypted transfer method. Do not place the workspace
or secrets in an unencrypted public file share.

Copy the whole project root to a clearly named destination on the Laptop, for
example:

```text
C:\Users\<LaptopUser>\Documents\DIONA
```

Keep the directory structure intact. In particular, retain:

- `.git` if you want the copied workspace's Git history and branches.
- `DIONA.code-workspace`, root `.gitignore`, and source files.
- The complete `diona-hub`, `diona-dashboard`, and `docs` folders.
- Untracked but needed files such as the user manual, architecture/appendix
  files, evidence notes, and assets. Review `git status --short` because these
  may not appear in GitHub or in a fresh clone.
- Any original evidence/video files needed for the defense. Transfer
  sensitive evidence separately and keep access restricted.

### Do not transfer machine-specific runtime folders as working dependencies

The Laptop should recreate these locally rather than use copies from the
Desktop:

- Python virtual environments: `.venv`, `venv`, and `__pycache__`.
- Node dependencies/build output: `node_modules`, `dist`, and `build`.
- Temporary logs, caches, and test outputs not required as research evidence.

These are machine- and path-dependent and can be large. Reinstall from the
existing dependency manifests after copying. Do not alter dependency versions
or manifests solely to make the copy work.

### Keep secrets and live data separate

The project `.gitignore` excludes local configuration and runtime files from
Git. A folder copy may still include them, so inspect before transfer. For the
Laptop working copy, do **not** copy these unless the Laptop is intentionally
being prepared as a live host and the transfer is encrypted and authorized:

- `diona-hub/.env`
- `diona-dashboard/.env.local`
- Pi `config.json` files containing the node API key
- `diona-hub/certs/ca.key` or `diona-hub/certs/server.key`
- A live PostgreSQL database, SQLite database, or database export containing
  real alert/user data
- Telegram bot token, chat ID, passwords, API keys, or private keys

Keep `.env.example` and `diona-dashboard/.env.example`; they are templates and
do not contain the live credentials. Never send secrets in chat or include
them in the defense video. If a database export is required as evidence, store
it in a restricted encrypted location and transfer it only if the panel or
research process requires it.

## 3. Verify the Laptop copy

1. Eject the transfer drive safely, connect it to the Laptop, and copy the
   project root to the chosen destination.
2. Open PowerShell in the copied root and verify the folder structure:

   ```powershell
   Get-ChildItem -Force
   ```

   Confirm the expected `diona-hub`, `diona-dashboard`, and `docs` folders
   exist. Check that needed untracked documents and media are present.
3. If `.git` was included, inspect Git state without resetting or cleaning
   anything:

   ```powershell
   git status --short
   git --no-pager log -1 --oneline
   ```

   The copied repository may report untracked files; preserve them. Do not run
   `git clean`, `git reset --hard`, or checkout commands that discard local
   work.
4. Compare a few important file sizes or hashes between Desktop and Laptop
   when integrity is important. For example, on each machine:

   ```powershell
   Get-FileHash .\docs\user-manual.md -Algorithm SHA256
   ```

   The hashes should match for files copied without modification.

## 4. Set up development dependencies on the Laptop

This section is for code/document work on the Laptop. It does **not** make the
Laptop the live demo hub.

### Python hub environment

1. Install the same supported Python version used for the project on the
   Desktop, then check it on the Laptop:

   ```powershell
   py --version
   ```

2. In PowerShell, create a fresh virtual environment and install the
   repository-pinned backend requirements:

   ```powershell
   $DionaRoot = 'C:\Users\Pybox\Documents\DIONA'  # Change to the Laptop copy.
   Set-Location (Join-Path $DionaRoot 'diona-hub')
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Do not copy the Desktop `.venv` folder. If an install fails, record the
   exact error and Python version before changing any dependency.

### Dashboard environment

1. Install Node.js/npm at a version compatible with the project's Vite
   dependencies, then check:

   ```powershell
   node --version
   npm --version
   ```

2. Install from the existing lockfile:

   ```powershell
   $DionaRoot = 'C:\Users\Pybox\Documents\DIONA'  # Change to the Laptop copy.
   Set-Location (Join-Path $DionaRoot 'diona-dashboard')
   npm ci
   ```

3. Do not copy `node_modules` or `dist` from the Desktop. Do not start the
   dashboard on the Laptop for the defense unless you are intentionally
   migrating the hub and validating its database, TLS, firewall, and Pi
   connectivity first.

### VS Code workspace

Open the copied `DIONA.code-workspace` from its new Laptop path. If a setting
or task contains an absolute Desktop path, update that setting in the Laptop
copy only. Do not overwrite or silently modify the Desktop copy while
preparing the Laptop workspace.

## 5. Keep the Desktop as the live demo host

When the Laptop is only a working copy:

- Start/restart the hub and dashboard on the Desktop, not the Laptop.
- Keep the Desktop's current `DIONA_HOST`, PostgreSQL service, TLS files,
  firewall rule, and local environment intact.
- Keep the Pi shipper configuration using the Desktop hub hostname and
  `https://diona-hub:5001`; confirm the hostname mapping on both Pis still
  resolves to the Desktop's current hotspot address.
- If the hotspot changes, follow
  [the hotspot reconfiguration and demo runbook](./hotspot-reconfiguration-and-demo-runbook.md).
- Before recording, verify both nodes are online in the Desktop dashboard and
  perform only the approved, bounded lab tests that match the installed
  Snort rules.
- Never run the Desktop and Laptop hubs simultaneously against the same
  node identity/API key while presenting them as one deployment. That can
  create split or confusing records.

If source or documentation changes are made on the Laptop, copy the changed
files back to the Desktop using the same secure transfer method before
recording. Review the Desktop's Git status and inspect the diff first. Keep
the original evidence and any unrelated local files.

## 6. Optional: if the Laptop must become the live hub

This is a separate migration, not a consequence of copying the workspace. Do
not perform it immediately before the defense without time to test it
end-to-end. The Laptop will have its own network addresses, firewall,
environment, database service, and file paths.

Before switching:

1. Back up the active Desktop database and verify the export. Identify whether
   the active database is PostgreSQL or SQLite; do not assume the database
   shown in a sample config is the one currently used.
2. Securely transfer or recreate the database on the Laptop and validate the
   restored users, nodes, and alert records.
3. Install dependencies on the Laptop and create its own private `.env`.
   Set `DIONA_HOST` to the Laptop's active hotspot address, enable TLS, and
   configure the correct database URL. Do not copy `.env` through an
   unencrypted channel.
4. Configure the Laptop firewall narrowly for TCP 5001 from the two Pi
   addresses. Keep PostgreSQL bound to loopback; do not open port 5432 to the
   hotspot.
5. Decide the TLS approach deliberately:
   - If securely transferring the existing server certificate/key, preserve
     its private-key confidentiality and verify the certificate's
     `diona-hub` SAN and validity. Distribute only the CA certificate.
   - If generating a new CA/server certificate, securely install the new
     public CA certificate on both Pis and update their shipper configuration.
     Do not disable certificate checks or regenerate keys casually.
6. Update the `diona-hub` hostname mapping on Windows and both Pis to the
   Laptop's current address, update the Pi shipper URLs if needed, and verify
   CA-validated HTTPS from each Pi.
7. Start the Laptop hub/dashboard and both Pi shippers. Verify heartbeat,
   alert ingestion, database persistence, and Telegram delivery from each
   node before recording.
8. Do not describe the Laptop migration as complete until both nodes have
   passed those checks and the evidence is saved.

The preferred plan for this defense remains: **Laptop for workspace editing;
Desktop for the known live demo and recording setup**, unless the user
explicitly chooses and validates the Laptop migration.
