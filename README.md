# ExaPlay API Backend

This repository provides a backend service for controlling and monitoring
[ExaPlay](https://docs.exaplay.one) compositions via a clean HTTP
interface. ExaPlay exposes a TCP text protocol and an optional OSC
interface which can be cumbersome to consume directly. This
application translates REST calls into ExaPlay TCP commands and, when
enabled, subscribes to ExaPlay's OSC status updates and rebroadcasts
them to clients over a WebSocket endpoint.

## Features

- **Play/Pause/Stop** compositions on an ExaPlay host over TCP.
- **Seek** to a specific time on timeline compositions or jump to a cue/clip
  in cuelist compositions.
- **Get and set volume** for a composition.
- **Query playback status** (state, time, frame, clip index, duration).
- **Query ExaPlay version** directly from the running engine.
- **Optional OSC listener**: when enabled via environment flag the service
  subscribes to ExaPlay OSC status bundles and forwards them to
  connected WebSocket clients under `/ws/status`.
- **API key protection** on all routes except the health‐check.
- **JSON structured logging** with a unique trace identifier on each request.
- **Docker & docker‑compose** configuration for easy deployment.
- **Test suite** using `pytest` and `httpx` with a mocked ExaPlay TCP server.

## Quick Start

### Requirements

- Python 3.12 or newer.
- ExaPlay running on the same LAN with its **TCP Listen** feature
  enabled. Consult the ExaPlay documentation under
  _Comm → TCP Listen_ for details.
- (Optional) ExaPlay configured to emit OSC status bundles under
  _Comm → OSC OUT_.

### Running Locally

Clone the repository and install dependencies. It is recommended to
use a virtual environment:

```bash
git clone <this repository>
cd exaplay_service
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Set the required environment variables (replace the values with your
ExaPlay host/IP, ports and secret API key):

```bash
export EXAPLAY_HOST=192.168.1.100
export EXAPLAY_TCP_PORT=7000
export API_KEY=SuperSecretToken
# Optional OSC support
export EXAPLAY_OSC_ENABLE=true
export EXAPLAY_OSC_PREFIX=exaplay
export EXAPLAY_OSC_LISTEN=0.0.0.0:8000

uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Navigate to `http://localhost:8000/docs` to view the OpenAPI
documentation. All endpoints (except `/healthz`) require an
`Authorization: Bearer <API_KEY>` header.

### Using Docker

The service ships with a multi‑stage `Dockerfile` and a
`docker-compose.yml` for convenience. Build and start the service
with:

```bash
cd exaplay_service
docker-compose up --build
```

Configure your ExaPlay instance to accept TCP control messages from
the container's network and, optionally, to emit OSC status bundles
to the container's OSC listener port (default `8000`).

### Environment Variables

| Variable             | Default        | Description                                                          |
| -------------------- | -------------- | -------------------------------------------------------------------- |
| `EXAPLAY_HOST`       | required       | IP or hostname of the ExaPlay machine.                               |
| `EXAPLAY_TCP_PORT`   | required       | TCP port ExaPlay listens on (Comm → TCP Listen).                     |
| `EXAPLAY_OSC_ENABLE` | `false`        | When `true`, enables the OSC listener and WebSocket event streaming. |
| `EXAPLAY_OSC_PREFIX` | `exaplay`      | OSC prefix configured in ExaPlay (Comm → OSC Prefix).                |
| `EXAPLAY_OSC_LISTEN` | `0.0.0.0:8000` | Host and port to bind the OSC listener (`host:port`).                |
| `API_KEY`            | required       | Static token used for Bearer authentication on all routes.           |
| `LOG_LEVEL`          | `INFO`         | Python logging level for the application.                            |
| `CORS_ALLOW_ORIGINS` | (empty)        | Comma‑separated list of origins allowed by CORS.                     |

### Sample Usage

These examples assume an API key of `SuperSecretToken` and a
composition named `showA` in your ExaPlay project.

#### Play a Composition

```bash
curl -X POST \
  -H "Authorization: Bearer SuperSecretToken" \
  http://localhost:8000/compositions/showA/play
# Response: HTTP 200 on success
```

#### Jump to Cue #3 in a Cuelist

```bash
curl -X POST \
  -H "Authorization: Bearer SuperSecretToken" \
  -H "Content-Type: application/json" \
  -d '{"index": 3}' \
  http://localhost:8000/compositions/cuelist1/cue
# Followed by play if not already playing
```

#### Seek to a Time on a Timeline

```bash
curl -X POST \
  -H "Authorization: Bearer SuperSecretToken" \
  -H "Content-Type: application/json" \
  -d '{"seconds": 12.5}' \
  http://localhost:8000/compositions/showA/cuetime
```

#### Get Current Status

```bash
curl -H "Authorization: Bearer SuperSecretToken" \
     http://localhost:8000/compositions/showA/status
# {"state":"playing","time":12.5,"frame":312,"clipIndex":-1,"duration":300.0}
```

#### Query ExaPlay Version

```bash
curl -H "Authorization: Bearer SuperSecretToken" \
     http://localhost:8000/version
# {"exaplayVersion":"2.21.0.0"}
```

### Running Tests

The test suite uses `pytest` and an in‑process mocked ExaPlay server
that emulates the TCP protocol. To execute the tests, run:

```bash
cd exaplay_service
pytest -q
```

Tests cover the request/response mapping logic, the TCP client,
authentication behaviour, and integration between the API and the
mocked server. A coverage report is produced by default and should
exceed 85 % for the ExaPlay‑specific modules.

## Security Notes

- **Do not expose ExaPlay's TCP or OSC ports directly to the
  internet.** This API provides the security boundary and should be
  the only interface exposed through your firewall or reverse proxy.
- Endpoints require a static API key sent in the `Authorization`
  header using the Bearer scheme. Ensure the token is kept secret
  and rotated periodically.
- Structured logs include a per‑request trace identifier. Command
  payloads and secrets are not logged.

## License

This project is provided without warranty under the MIT licence. See
`LICENSE` for more information.
