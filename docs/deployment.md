# Deployment

The image runs as uid 1000. `TIDAL_TOKEN_PATH`, `TIDAL_GRABS_PATH` and `TIDAL_DOWNLOAD_PATH` must be writable by it.

## Docker compose

```yaml
services:
  tidalidarr:
    image: ghcr.io/dorskfr/tidalidarr:latest
    ports:
      - "8000:8000"
    environment:
      LIDARR_API_URL: http://lidarr:8686/api/v1
      LIDARR_API_KEY: ${LIDARR_API_KEY}
      TIDAL_CLIENT_ID: ${TIDAL_CLIENT_ID}
      TIDAL_CLIENT_SECRET: ${TIDAL_CLIENT_SECRET}
      TIDAL_DOWNLOAD_PATH: /downloads
      TIDAL_TOKEN_PATH: /config/token.json
      TIDAL_GRABS_PATH: /config/grabs.json
    volumes:
      - ./config:/config
      - ./downloads:/downloads
```

Lidarr must see the same `/downloads` folder to import from it.

## Kubernetes

```yaml
# kustomization.yaml
namespace: media
resources:
  - deployment.yaml
configMapGenerator:
  - name: tidalidarr
    literals:
      - LIDARR_API_URL=http://lidarr:8686/api/v1
      - TIDAL_DOWNLOAD_PATH=/downloads
      - TIDAL_TOKEN_PATH=/config/token.json
      - TIDAL_GRABS_PATH=/config/grabs.json
---
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: tidalidarr
spec:
  selector:
    matchLabels: { app: tidalidarr }
  template:
    metadata:
      labels: { app: tidalidarr }
    spec:
      containers:
        - name: tidalidarr
          image: ghcr.io/dorskfr/tidalidarr:latest
          envFrom:
            - configMapRef: { name: tidalidarr }
            - secretRef: { name: tidalidarr } # LIDARR_API_KEY, TIDAL_CLIENT_ID, TIDAL_CLIENT_SECRET
          ports:
            - { name: http, containerPort: 8000 }
          readinessProbe:
            httpGet: { path: /, port: http }
          volumeMounts:
            - { name: config, mountPath: /config }
            - { name: downloads, mountPath: /downloads }
      volumes:
        - name: config
          persistentVolumeClaim: { claimName: tidalidarr-config }
        - name: downloads
          persistentVolumeClaim: { claimName: shared-downloads }
```

## Build

```sh
make docker/build   # ghcr.io/dorskfr/tidalidarr:<pyproject version>
make scan           # Trivy on the image, fails on any CVE
```
