# Windows VM Deployment With IIS

This profile is suitable when the customer prefers Windows Server operations.

## Components

- IIS serves the frontend static build.
- IIS reverse proxies `/api/*` to FastAPI on `127.0.0.1:8081`.
- IIS serves or proxies `/assets/*` depending on file storage strategy.
- FastAPI runs as a Windows Service.
- Background worker runs as a Windows Service.
- PostgreSQL is installed directly on the VM or, preferably, on a separate database VM.
- MinIO can run as a local/internal container for S3-compatible object storage.
- Redis or a queue service is installed directly if background jobs require it.

## Request Flow

```text
Browser
  -> IIS HTTPS site
    -> / static frontend files
    -> /api reverse proxy to FastAPI
    -> /assets static/proxy route for images and files
```

## IIS Setup

Recommended IIS modules:

- URL Rewrite.
- Application Request Routing.

Suggested bindings:

- HTTPS only in production.
- HTTP redirected to HTTPS.

Suggested routes:

- `/` -> frontend `dist/`.
- `/api/*` -> `http://127.0.0.1:8081/api/*`.
- `/health` -> `http://127.0.0.1:8081/health` or separate monitoring route.
- `/assets/*` -> static file directory or API/static backend. Both `/assets/corebox/*` and `/assets/field-photos/*` (photos uploaded from the field PWA or Import Center, stored in `runtime-data/core-photos`) are served by the API.

## FastAPI Windows Service

Use a service wrapper such as NSSM for the first deployment.

Example service command:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8081
```

Working directory:

```text
D:\GeoWorkbench\backend
```

Environment:

```text
GEOWORKBENCH_DATABASE_URL=postgresql+psycopg://user:password@db-server:5432/geoworkbench
GEOWORKBENCH_AI_PROVIDER=lmstudio
GEOWORKBENCH_AI_BASE_URL=http://<local-ai-host>:1234/v1
GEOWORKBENCH_AI_MODEL=google/gemma-4-12b-qat
GEOWORKBENCH_OBJECT_STORAGE_PROVIDER=s3
GEOWORKBENCH_S3_ENDPOINT_URL=http://127.0.0.1:9000
GEOWORKBENCH_S3_BUCKET=geoworkbench
GEOWORKBENCH_S3_ACCESS_KEY=geoworkbench
GEOWORKBENCH_S3_SECRET_KEY=change-this
GEOWORKBENCH_S3_URL_MODE=proxy
```

## Deployment Steps

1. Install Python runtime.
2. Install PostgreSQL or configure external PostgreSQL connection.
3. Install backend package.
4. Run database migrations:

```powershell
cd D:\GeoWorkbench\backend
alembic upgrade head
```

5. Build frontend:

```powershell
cd D:\GeoWorkbench\frontend
npm install
npm run build
```

6. Copy `frontend/dist` to IIS site root.
7. Configure IIS reverse proxy for `/api`.
8. Create Windows Service for FastAPI.
9. Create Windows Service for workers when worker implementation is added.
10. Start internal MinIO if using object storage; see `docs/wiki/deployment/local-minio.md`.
11. Configure backup jobs for PostgreSQL and MinIO object data.

## Server Refresh Checklist

Use this sequence for a controlled UAT refresh:

1. Stop the FastAPI Windows Service.
2. Pull the approved branch and record the commit:

```powershell
git status --short --branch
git pull
git rev-parse HEAD
```

3. Install/update backend dependencies.
4. Run migrations from `backend`.
5. Build frontend from `frontend`.
6. Replace the IIS site `dist` folder atomically or during a short maintenance window.
7. Start the FastAPI Windows Service.
8. Verify `/health`, `/api/diagnostics/health`, sign-in, workbench, import, export, and correlation notes.

Keep the previous `dist` folder and backend release directory until the UAT smoke script passes.

## Smoke Test

After the Windows service and IIS reverse proxy are running, execute the UAT smoke script from the repository root:

```powershell
.\scripts\uat-smoke.ps1 -BaseUrl http://127.0.0.1:8081
```

For the production HTTPS binding:

```powershell
.\scripts\uat-smoke.ps1 -BaseUrl https://geowb.simproapps.in
```

The script checks health, diagnostics, local login, current user session, borehole list, and the first borehole workbench payload.

For handover evidence, save:

- Smoke script console output.
- Diagnostics response with secrets redacted.
- IIS HTTPS binding screenshot or exported configuration.
- Windows Service status screenshot or `Get-Service` output.
- PostgreSQL database and backup job evidence.
- Upload/export storage path or bucket evidence.

## Notes

- Do not expose Uvicorn directly to users; keep it behind IIS.
- Keep API bound to `127.0.0.1` unless using an internal load balancer.
- Use a dedicated service account.
- Store secrets outside source control.
