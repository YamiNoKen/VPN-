# Mini-VPN — Client / Server Dashboard

A frontend-only Streamlit prototype for the first Mini-VPN milestone: presenting the communication relationship between a VPN client and a VPN server.

## Current scope

- Client and server status panels.
- Conceptual client → encrypted UDP tunnel → server path.
- Simulated session controls and communication counters.
- Text-only navigation with a glass-effect sidebar.
- Light and dark appearance toggle.
- Client, Server, Communication, and Settings views.

**Important:** This branch contains frontend UI only. All addresses, statuses, counters, and session actions are illustrative. It does not create a TUN interface, open sockets, authenticate peers, encrypt packets, or establish a real VPN connection. No backend API is called.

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

## Run the frontend

From the repository root:

```bash
streamlit run client/app.py
```

Streamlit opens the dashboard in your browser. Use **Connect (demo)** on the Overview page to switch the displayed demo state. This does not start a network connection.

## Next milestone

Once the UI is reviewed, implement and test the basic client/server communication separately, then connect real status data to the dashboard. Keep the frontend clearly separated from networking and cryptographic code.
