# Field PWA

The Field PWA is the no-app-store mobile path for GeoWorkbench. It runs from the browser and can be installed on iPhone, iPad, Android, or desktop as a lightweight field capture app.

Open:

```text
https://geowb.simproapps.in/field
```

## Purpose

- Select an existing borehole for field updates.
- Create a new site borehole draft with collar and depth metadata.
- Capture lithology interval information.
- Capture runtime parameters whose final template is still being refined.
- Upload Excel, LAS, geophysical PDF, corebox images, and site photos.
- Capture a corebox or site photo directly from the phone camera.
- Sync the submission to the central GeoWorkbench backend.

## Install On iPhone Or iPad

1. Open Safari.
2. Go to `https://geowb.simproapps.in/field`.
3. Sign in.
4. Tap Share.
5. Tap Add to Home Screen.
6. Open Reliance GeoWorkbench Field from the home screen.

## Install On Android

1. Open Chrome.
2. Go to `https://geowb.simproapps.in/field`.
3. Sign in.
4. Use the browser menu and choose Install app or Add to Home screen.

## Notes For UAT

- Flutter remains the preferred native field app for deeper offline, camera, and push notification workflows.
- The PWA is the immediate fallback when users cannot install an APK or app-store build.
- Field submissions are stored in the same backend workflow as the Flutter app.
- File uploads are associated with the selected borehole and are available to the central web import/workbench flow.

## Offline And Server Errors

- With no connection, **Sync interval** saves the interval on the device and shows "No connection. Interval saved on this device…". Photos are kept the same way.
- If the phone is online but the server is down or failing (HTTP 5xx, 408, 429), the interval is also saved on the device: "Server not reachable. Interval saved on this device; it will be sent automatically when the server is back." Before December 2026 this case lost the interval.
- Waiting items are retried every 30 seconds while online, and when the connection returns. The banner shows how many are waiting.
- Validation or permission errors (4xx) are not retried; the message explains what to fix.
- Field accounts need the **Mobile capture** permission in the Access Matrix.

Code: `frontend/src/field/fieldOutbox.ts` (`isRetryableError`, `OUTBOX_RETRY_MS`) and `frontend/src/field/FieldPwaApp.tsx`.

## Capture Details (December 2026)

- **Borehole form.** Depth and coordinate fields must be numbers; otherwise **Create borehole** stays disabled and says which fields to fix. Total depth is kept as entered; the current (drilled) depth is stored separately.
- **Interval form.** After a sync (or saving offline) the next interval starts at the previous To depth, and recovery, RQD, seam, colour, features, remarks and runtime parameter values are cleared. Tapping Sync twice sends one interval.
- **Runtime parameters.** Water level, drilling status and other parameters are saved with the interval and shown on the web in Interval details as **Runtime parameters (field)**.
- **Photos.** Enter an optional **Photo depth From/To** before choosing Image or Camera. The photo becomes a corebox at once (Coreboxes count on the web), at that depth or as "depth not mapped".
- **Wrong files.** A file that does not match the button (for example a text file under LAS) is refused with a message.
- **Sign-out.** If items are still waiting, the app asks before signing out. Waiting items belong to the user who saved them and are sent only when that user signs in again on this device.
- **Header icons.** The icons are labelled: theme, refresh/send waiting items, sign out.
