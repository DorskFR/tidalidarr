# API

## Lidarr sync

With `LIDARR_ENABLED=true`, tidalidarr polls Lidarr's missing albums every minute, downloads the top Tidal hit for each, then asks Lidarr to import the folder.

Queue a Tidal album by id: replace `https://listen.tidal.com` in an album URL with the tidalidarr URL.

```sh
curl http://localhost:8000/album/190865929
curl http://localhost:8000/queue
```

## Search and grab

An external downloader API: a media manager searches it like an indexer and hands it grabs like a download client. Set `TIDALIDARR_API_KEY` to enable it; every call needs the `X-Api-Key` header. `LIDARR_ENABLED=false` runs only this API.

| Route | Body | Returns |
|---|---|---|
| `GET /health` | | `{logged_in, auth_url}` |
| `POST /search` | `{artist, album, year?}` | Albums best first: `{id, title, artist, year, tracks, duration, quality, upc, info_url, confidence}` |
| `POST /grabs` | `{id}` (album id) | `202` with the grab job |
| `GET /grabs/{id}` | | `{id, status, progress, tracks_done, tracks_total, error, output_path, ...}` |
| `DELETE /grabs/{id}` | | `204`: cancels an active grab (removing its files) or forgets a finished one |

- Status is one of `queued`, `downloading`, `completed`, `failed`, `cancelled`.
- `output_path` is set once completed.
- Search and grab answer `503` while Tidal is not logged in.
- Jobs are kept in `TIDAL_GRABS_PATH` and resumed on restart; a download is retried `TIDAL_MAX_ATTEMPTS` times before failing. Finished jobs are forgotten after 30 days.

```sh
curl -H "X-Api-Key: $KEY" -d '{"artist": "Sekai No Owari", "album": "Scent of Memory"}' http://localhost:8000/search
curl -H "X-Api-Key: $KEY" -d '{"id": "190865929"}' http://localhost:8000/grabs
curl -H "X-Api-Key: $KEY" http://localhost:8000/grabs/190865929
```
