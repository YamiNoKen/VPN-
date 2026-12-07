# Mini-VPN Lab

A frontend-only Streamlit prototype for the Mini-VPN client/server project. The welcome page is the entry point and links to the client/server dashboard.

## Current scope

- Simple Mini-VPN welcome page with a blue gradient hero.
- Light and dark theme toggle on the welcome page.
- Translucent glass-style panels and responsive layout.
- Direct navigation from the welcome page to the existing client/server dashboard.
- Dashboard views for Overview, Client, Server, Communication, and Settings.

**Important:** The current application is a frontend prototype. Dashboard addresses, statuses, counters, and session actions are illustrative. It does not create a TUN interface, open sockets, authenticate peers, encrypt packets, or establish a real VPN connection. No backend API is called.

## Requirements

Use Python 3.11 and install the project dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the application

From the repository root:

```bash
streamlit run client/home.py
```

The welcome page opens first. Select **Open client/server dashboard** to navigate to `client/app.py`.

To launch the dashboard directly instead:

```bash
streamlit run client/app.py
```

## Next milestone

Implement and test basic client/server communication separately, then connect real status data to the dashboard. Keep the frontend clearly separated from networking and cryptographic code.
