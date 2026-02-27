# OVERLAN

The Home Assistant of Networking. A unified, plugin-based controller.

## Architecture

OVERLAN is structured as a monorepo containing:
- `core/`: Python FastAPI backend.
- `frontend/`: React + Vite frontend.
- `devices.yaml`: The device inventory configuration.
- `justfile`: Common commands for development.

## Requirements
- `uv` (for Python dependency management and typechecking via Astral `ty`)
- `pnpm` (for Node dependency management)
- `just` (for running commands)

## Usage

Start by opening two separate terminal tabs at the root of the project to run both layers simultaneously.

### 1. Install Dependencies
```bash
just install
```
This will automatically handle installing all Python requirements using `uv` and all React requirements using `pnpm`.

### 2. Configure Your Network
OVERLAN is data-driven. Define your switches, routers, and firewalls in `devices.yaml` located in the root directory.

Here is an example structure of what to put in `devices.yaml`:

```yaml
devices:
  # Example 1: Integrating an OPNsense firewall via its REST API
  - name: "OPNsense Router"
    ip: "192.168.1.1"
    brand: "opnsense"
    model: "Firewall Gateway"
    auth:
      api_key: "YOUR_API_KEY"
      api_secret: "YOUR_API_SECRET"
    protocol: "https"

  # Example 2: Integrating a web-scraped switch
  - name: "Switch-Hasivo"
    ip: "192.168.1.25"
    brand: "hasivo"
    model: "S600WP-4GT-2SX-SE"
    auth:
      username: "admin"
      password: "password123"
    protocol: "http"

  # Example 3: Integrating an SNMP switch
  - name: "Switch-Layer3"
    ip: "192.168.1.26"
    brand: "onti"
    model: "ONT-S508CL-8S"
    auth:
      community: "public"
    protocol: "snmp"
```

#### Note on OPNsense Permissions
When creating the API Key in OPNsense (**System > Access > Users**), the user must have at least the following privileges assigned:
- `Status: Interfaces`
- `Diagnostics: System Activity`

The supported values for `brand` maps to the custom Python drivers in `core/drivers/` (e.g. `hasivo`, `onti`, `opnsense`, `tplink`).

### 3. Run the Backend Server
```bash
just backend
```
This starts the async Python FastAPI server on `http://localhost:10000`. It will read your `devices.yaml`, initialize the appropriate object-oriented drivers, and begin polling the hardware sequentially to stream live metrics over a WebSocket.

### 4. Run the Dashboard
```bash
just frontend
```
This starts the React + Vite frontend. It will output a local URL (usually `http://localhost:5173` or `http://localhost:10173`). Open this URL in your web browser to view the Live Network Dashboard!

## Code Quality
When developing new features or adding new drivers, you can use these commands to ensure your code is clean and type-safe before committing:

- **`just lint`**: Runs `ruff` for the Python codebase and `eslint` for the React components.
- **`just ty`**: Runs Astral's `ty` to strictly validate Python typing, and runs `tsc` to typecheck the TypeScript frontend.
- **`just test`**: Runs the backend `pytest` suite located in `core/tests/`.
