<img src="docs/assets/icon.svg" width="64" height="64" alt="">

# tidalidarr

Downloads the albums Lidarr is missing from Tidal, and serves a search and grab API for other media managers.

[![CI](https://github.com/DorskFR/tidalidarr/actions/workflows/build-and-test.yaml/badge.svg)](https://github.com/DorskFR/tidalidarr/actions/workflows/build-and-test.yaml)
[![image](https://img.shields.io/github/v/release/DorskFR/tidalidarr?label=ghcr.io)](https://github.com/DorskFR/tidalidarr/pkgs/container/tidalidarr)
[![license](https://img.shields.io/github/license/DorskFR/tidalidarr)](LICENSE)

```mermaid
flowchart LR
  lidarr[Lidarr] -->|missing albums| svc[tidalidarr]
  manager[media manager] -->|search, grab| svc
  svc -->|search, stream| tidal[Tidal API]
  svc -->|FLAC + tags| dl[(/downloads)]
  svc -->|import| lidarr
```

Albums only, FLAC only, top search hit only. A Tidal subscription is required.

## Quick start

```sh
docker run --rm -p 8000:8000 \
  -e LIDARR_ENABLED=false \
  -e TIDAL_CLIENT_ID=<id> -e TIDAL_CLIENT_SECRET=<secret> \
  -e TIDAL_TOKEN_PATH=/config/token.json \
  -v "$PWD/config:/config" -v "$PWD/downloads:/downloads" \
  ghcr.io/dorskfr/tidalidarr:latest
```

```console
$ curl -s localhost:8000/version
{"version":"0.3.0"}
$ curl -s localhost:8000/auth
https://link.tidal.com/ABCDE
```

Open the `/auth` link once to authorize the device. The token is saved to `TIDAL_TOKEN_PATH` and refreshed automatically.

## Endpoints

| Method | Path | Returns |
|---|---|---|
| `GET` | `/version` | `{"version": "x.y.z"}` |
| `GET` | `/healthz` | `200 OK` when logged in to Tidal, `401` otherwise |
| `GET` | `/auth` | Device authorization link, or `Logged in` |
| `GET` | `/queue` | Queued, ready and not-found albums |
| `GET` | `/album/{id}` | Queues a Tidal album by id |
| `POST` | `/search` | Albums ranked best first, with a confidence score |
| `POST` | `/grabs` | Starts a grab, `202` with the job |
| `GET` | `/grabs/{id}` | Grab status and progress |
| `DELETE` | `/grabs/{id}` | Cancels an active grab or forgets a finished one |

`/search` and `/grabs` need `TIDALIDARR_API_KEY` set and an `X-Api-Key` header. Details in [docs/api.md](docs/api.md).

## Configuration

| Variable | Default | Effect |
|---|---|---|
| `LIDARR_ENABLED` | `true` | Sync Lidarr's missing albums |
| `LIDARR_API_URL` | `http://127.0.0.1:8686/api/v1` | Lidarr API |
| `LIDARR_API_KEY` | required with Lidarr | Lidarr API key |
| `TIDAL_CLIENT_ID`, `TIDAL_CLIENT_SECRET` | required | Tidal API client credentials |
| `TIDAL_DOWNLOAD_PATH` | `/downloads` | Where albums are written |
| `TIDAL_TOKEN_PATH` | `token.json` | Tidal token, must be writable |
| `TIDAL_GRABS_PATH` | `grabs.json` | Grab jobs, resumed on restart |
| `TIDALIDARR_API_KEY` | unset | Enables `/search` and `/grabs` |
| `TIDALIDARR_UVICORN_PORT` | `8000` | Listen port |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

Logs are logfmt on stderr. All settings are in the `BaseSettings` models; compose and Kubernetes examples are in [docs/deployment.md](docs/deployment.md).

## Limitations

- Albums only: no singles, playlists or videos.
- Lidarr matching uses the top search hit; Japanese titles are retried romanized.
- Downloads are paced (about 2 s between requests, 5 s between tracks) to stay under Tidal's rate limits.

## Development

```sh
git clone https://github.com/DorskFR/tidalidarr && cd tidalidarr
make setup
make lint test
make run
```

The checks at a commit and a push are listed in `kihon.toml`; [kihon](https://github.com/DorskFR/kihon) runs them.

## License

[MIT](LICENSE). Private use only; redistributing downloaded music is prohibited. `Tidal` is a trademark of its owner, see the [Tidal terms](https://tidal.com/terms).
