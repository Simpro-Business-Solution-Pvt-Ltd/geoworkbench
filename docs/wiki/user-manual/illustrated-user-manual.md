# GeoWorkbench User Manual

**Reliance Coal Borehole Workbench: web application and Field PWA**

[Download the PDF version](/wiki/user-manual/GeoWorkbench-User-Manual.pdf)

Version: branch `strategy/reliance-enterprise-poc-20261123` · December 2026

---

## 1. About GeoWorkbench

GeoWorkbench brings borehole data into one place: lithology logs, geophysical (LAS) curves, core photos and field observations. Geologists can review it, correct it with a recorded reason and deliver a checked export.

There are two applications:

| Application | Who uses it | Where |
| --- | --- | --- |
| **Web application** | Central geologists, data specialists, reviewers, administrators | Desktop browser, for example `http://<server>:5174` |
| **Field PWA** | Site geologists and field engineers | Phone or tablet browser at `http://<server>:5174/field` |

### The workflow at a glance

1. **Capture.** Field staff record intervals, photos and files in the Field PWA, online or offline.
2. **Import.** Data specialists bring in Excel lithology workbooks and LAS logs and merge them into the right borehole.
3. **Review.** Geologists inspect the log, check readings at any depth, run validation and correct intervals with a reason.
4. **Compare.** Correlation lines up several boreholes by depth or elevation to check seam continuity.
5. **Deliver.** The borehole is approved and exported as Excel, CSV or LAS.

### Roles

| Role | Typical work |
| --- | --- |
| System Admin | Users, roles, settings and all workflows |
| Central Geologist | Review, correction, import, export and approval |
| QA Reviewer | Viewing, export and approval |
| Developer | Viewing and access management (Access Matrix). Grant more permissions if the role is used for review |
| Site Geologist | Field capture through the PWA |
| Viewer | Read-only viewing of dashboards and displays |

> **Note:** Permissions set in **Access Matrix** are enforced: a user without a permission does not see the action, and the server refuses it.

---

## 2. Signing in

1. Open the web application in your browser.
2. Enter the **username** and **password** given to you and choose **Secure Sign in**.
3. **Sign in with Entra ID** is for organisations that use Microsoft sign-in. It works only where Entra has been configured.
4. Use the sun/moon button to switch between the light and dark themes.

![Sign-in page](/wiki/user-manual/01-sign-in.png)

*Figure 1. Sign-in page.*

To sign out, open your name in the top-right corner and choose **Logout**.

> **Tip:** After five wrong passwords the account is locked for a short time. Ask an administrator if you are locked out.

---

## 3. The dashboard

The dashboard is the starting point. It shows:

- **Summary tiles:** Active boreholes, Historic boreholes (those already approved for export), total depth and the selected borehole.
- **Quick actions:** Capture / Upload, New Borehole, Review Log, Correlate and Export.
- **Borehole Map:** collar locations. The caption says how many boreholes are plotted and how many have no coordinates.
- **Active Boreholes:** five per page. Use **Prev** and **Next** to page through them, and click a row to select that borehole.
- **Workspace Setup:** choose a **Borehole** and a **Display**, then open the workbench.

![Dashboard](/wiki/user-manual/02-dashboard.png)

*Figure 2. Dashboard with MGCA-08 selected.*

> **Always check the header.** The borehole code and project/site in the top bar show which borehole you are working on. Check it before any import, correction or export.

### Create a borehole

1. Choose **New Borehole**.
2. Enter a unique **Borehole code**, title, **Project code** and **Site code**.
3. Enter **Total depth** if you know it. If you leave it at 0, it is filled in from the first LAS log you import.
4. Fill in coordinates, RL and water level only where you have real values. Leave the others blank.
5. Choose **Create and open import**. The new borehole opens in the Import Center.

![Create borehole dialog](/wiki/user-manual/03-new-borehole.png)

*Figure 3. Creating a borehole.*

---

## 4. The Workbench

The Workbench is where you review a borehole. Open it from **Workbench** in the left menu, or with **Open Workbench** on the dashboard.

![Workbench](/wiki/user-manual/04-workbench.png)

*Figure 4. Workbench for MGCA-08.*

| Area | What it shows |
| --- | --- |
| **Summary tiles** (top) | Total depth, intervals, curves, coreboxes, curve coverage and correction progress |
| **Validation** (left) | Errors, warnings and information from the quality rules |
| **AI Workflow** (left) | Assistant summary and review suggestions |
| **Borehole Log** (centre) | Depth, Lithology, Seam, Recovery, Curves, Remarks and AI tracks on one depth scale |
| **Depth Metadata** (right) | Details of the selected interval |
| **Curve Catalog** (right) | Each curve with its unit, depth range and sample count |
| **Interpretation Queue** (bottom) | Items that need a geologist's attention |
| **Evidence Coverage** (right) | What evidence exists for this borehole (lithology, seams, curves, images) |

### 4.1 Move around the log

- **Scroll** the log up and down.
- **Zoom in**, **Zoom out** and **Full depth** are in the footer under the log.
- **Drag up or down** on a track to zoom to that depth range.
- Hold **Ctrl** or **Alt** and use the mouse wheel to zoom at the pointer.
- The footer shows the **Visible** range and the full **Domain**.
- **Diagnostics** shows technical viewport details.

![Zoomed log](/wiki/user-manual/07-zoomed-log.png)

*Figure 5. Log zoomed to 362–605 m.*

### 4.2 Hover readings

Move the pointer over a curve track to see a quick preview of the readings at that depth. To switch previews off, choose **Tooltips on** in the footer.

![Hover tooltip](/wiki/user-manual/06-hover-tooltip.png)

*Figure 6. Hover preview of curve values.*

### 4.3 Depth cross-section card

**Click** anywhere on the log to open the **Depth cross-section** card. It lists:

- the clicked depth and the lithology interval at that depth
- the nearest measured sample for **every curve**, with its value, unit, sample depth and offset (Δ). Values are never interpolated.

If a curve has no data at that depth, the card says **No sample coverage**. Close the card with **×**, the **Esc** key or a click outside it. Click another depth to move the card.

![Depth card](/wiki/user-manual/05-depth-card.png)

*Figure 7. Depth card at 483.593 m. The ⚠ next to Caliper is explained below.*

> **⚠ Unit warnings:** A ⚠ next to a unit means the values don't fit their unit label. For example, MGCA-08's caliper is labelled **mm** in the source file, but its values (1.6–7.4) are typical of **inches**. Hover over the ⚠ to read the warning. GeoWorkbench never changes the data on its own; correct the source file and re-import it.

### 4.4 Units

All depths are stored in **metres**, and each curve type is stored in one standard unit:

| Curve | Stored unit |
| --- | --- |
| Density | g/cc (G/CC, GM/CC, G\CC and KG/M3 are converted on import) |
| Caliper | mm (INCH and CM are converted on import) |
| Resistivity | ohm.m |
| Point resistance | ohm |
| Spontaneous potential | mV |
| Natural gamma | API or cps (kept as logged, because they can't be converted into each other) |

LAS files indexed in **feet** are converted to metres when imported. To *display* other units, see [Preferences](#10-preferences).

### 4.5 Validation and AI review

- Choose **Run validation** after every import and after corrections. Imports do not run it by themselves, so the counts stay at zero until you do. On a large borehole it can take up to about 30 seconds. Click a finding to jump to that depth.
- **Generate AI review** rebuilds the list of suggestions from the current data and reports how many are open and how many need a manual correction. If nothing has changed, the list stays the same.
- **Accept** is only available for suggestions that carry a ready-made fix. Most suggestions (for example "Coal interval has no seam label") need you to make the correction yourself.
- **Reject** dismisses a suggestion.
- The assistant here is rule-based. A suggestion is a review aid, not a measurement.

---

## 5. Correcting an interval

Every correction records **who** made it, **when**, **what changed** and **why**.

1. In the Workbench, zoom in and **click the interval** you want to correct. Its details appear in **Depth Metadata**.
2. Check the depths, lithology, data stage and source row.
3. Choose **Edit correction**.
4. Change only the fields you have evidence for.
5. Enter a **Reason for correction**. This is required.
6. Optionally add the evidence: **Core photo ID**, **Curve key** and **Evidence depth**.
7. Choose **Save correction**.

![Correction editor](/wiki/user-manual/08-correction-editor.png)

*Figure 8. Correction editor with a reason and curve evidence.*

After saving, open **Correction history** under Depth Metadata to see the change, the person who made it and the time. Large boreholes can take a few seconds to show the update.

![Correction history](/wiki/user-manual/09-correction-history.png)

*Figure 9. Correction history.*

> **Approval note:** Correcting an interval of a borehole that is already **approved for export** withdraws the approval automatically, and the history records this. Approve the borehole again before producing a final export.

---

## 6. Importing data

Open **Import** in the left menu. The Import Center belongs to the borehole in the header.

![Import Center](/wiki/user-manual/10-import-center.png)

*Figure 10. Import Center: Register Source, Template Registry and Source Queue.*

### 6.1 Register and process a file

1. Under **Register Source**, choose the **Source type**: Excel lithology workbook, LAS geophysical log, Geophysical PDF, Corebox image batch or Mobile interval form. For **Corebox image batch**, upload one photo at a time; each photo becomes a corebox when merged.
2. Choose **Choose file**, then **Add source**. The file appears in the **Source Queue** as *uploaded*.
3. Choose **Process**. GeoWorkbench detects the template or parser and creates a preview. The status changes to *parsed* (or *failed*, with a reason).
4. Open **Parse preview** to check the adapter, template, row count, depth range and any warnings.

> **Tip:** The queue updates by itself after each action. Don't upload the same file twice. A file that does not match the chosen type (for example a text file chosen as Excel) is refused with a message.

### 6.2 Merge into the borehole

Parsing only creates a preview. **Merging** changes the borehole.

1. Choose **Merge** on the processed file.
2. Choose the merge mode:
   - **Lithology (Excel):** *Replace overlapping depth range* or *Append only new depth rows*.
   - **Curves (LAS):** *Replace curves with same key* or *Append only new curves*.
3. Choose **Apply merge** once and wait for it to finish. A large LAS file takes about 15–25 seconds, and a progress note is shown under Source Queue.
4. Open the Workbench and check the interval and curve counts, depth range and units.

![Merge dialog](/wiki/user-manual/13-merge-dialog.png)

*Figure 11. Merge options for a LAS file.*

For an Excel workbook that describes a whole borehole, **Import borehole** loads it in one step.

### 6.3 Templates for new spreadsheet layouts

If a workbook layout isn't recognised, create a template once and reuse it:

1. In **Template Registry**, choose **+ New template** and give it a name and description.
2. Upload a **sample file**, choose the sheet and click the header row.
3. Choose **One borehole per file** or **Many boreholes in one sheet** (with the column that holds the code).
4. Map **From / To** (or From / Thickness), **Lithology** and any optional columns: seam, recovery, RQD, remarks and so on. Check that metres and percentages are mapped to the right fields.
5. Choose **Test template** and compare the interval count, depth range and seams with the source.
6. Choose **Create template**. Templates can later be edited (a new version is saved each time) or archived.

![Template mapping](/wiki/user-manual/11-template-mapping.png)

*Figure 12. Mapping the sample file's columns.*

![Template test](/wiki/user-manual/12-template-test.png)

*Figure 13. Test result: 6 intervals and 2 seams from 0 to 40 m, with lithology codes assigned.*

### 6.4 When an import fails

A file that does not match the chosen source type is refused when you choose **Add source**: a red message above the Source Queue gives the reason, and nothing is added. For example, a text file chosen as Excel, or a file named .las that is not a LAS log. Choose the right type or file and try again.

A file of the right type can still fail at **Process**, for example if the workbook layout is not recognised. It then shows **IMPORT FAILED** with the reason. Open **Parse preview** for details, fix the file or create a matching template, then upload it again.

![Failed import](/wiki/user-manual/14-import-failed.png)

*Figure 14. A file named .las that is not a LAS log is refused at upload.*

---

## 7. Exporting and approval

Open **Export** in the left menu.

![Export Center](/wiki/user-manual/15-export-center.png)

*Figure 15. Export Center.*

### 7.1 Generate an export

1. Choose the **Format**: Corrected Lithology Excel, Corrected Lithology CSV, Curve LAS or Curve CSV.
2. Choose the **Export template**. Use **New Template** or **Edit Template** to choose which columns are written.
3. Choose the **Correction stage**: Raw source, Field submitted, Central corrected draft or Approved final.
4. Set the **From / To depth** and tick the sections to include.
5. Read the **Readiness** checks.
6. Choose **Generate export**. The job appears in **Export History**. Choose **Download** and open the file to check it.

### 7.2 Approval and the "Approved final" stage

An export labelled **Approved final** can only be produced for a borehole that has been approved.

- Until the borehole is approved, the Readiness panel shows **Not approved for export** and "Approved final" can't be generated. Draft stages can still be exported.
- Choose **Approve for export** to approve the borehole. Approval is refused if validation errors remain. Approval re-checks the data first, so on a large borehole it can take up to about 30 seconds.
- Editing any interval afterwards **withdraws the approval** automatically.

![Approved final blocked](/wiki/user-manual/16-final-blocked.png)

*Figure 16. "Approved final" is blocked until the borehole is approved.*

![Approved](/wiki/user-manual/17-approved.png)

*Figure 17. After approval, the final stage is available.*

![Export history](/wiki/user-manual/18-export-history.png)

*Figure 18. Readiness checks and export history. Each job lists its stage, depth range, row count and interval stages.*

> **Check before delivery:** Open the downloaded file and compare its row count, units and a corrected row with the Workbench. The **Interval stages** on each job show how many intervals are corrected and how many are still raw.

---

## 8. Correlation

Correlation shows several boreholes side by side to compare lithology, seams and natural gamma.

1. Open **Correlation** in the left menu.
2. Choose **Choose Boreholes** and tick a small, related set, for example MGCA-08, MGCA-09 and MGCA-11. Loading many boreholes at once is slow.
3. Choose a **Focus seam**. Its top and bottom are linked across the columns. Choose the **Reference** borehole.
4. Choose **Depth** to align from the collar (0 m), or **RL** to align by elevation (collar RL minus depth).
5. Use **−**, **+** and **Full depth** to zoom. **Open** on a column opens that borehole in the Workbench.

![Correlation by depth](/wiki/user-manual/19-correlation-depth.png)

*Figure 19. Three MGCA boreholes aligned by depth, with seam LK-1-TOP linked.*

![Correlation by RL](/wiki/user-manual/20-correlation-rl.png)

*Figure 20. The same boreholes aligned by elevation (RL).*

> **Reading the gamma curve:** The red curve is natural gamma, **normalised per borehole** so you can compare its shape. Each column shows its gamma unit (API or cps). If the selected boreholes mix units, a ⚠ warning appears: compare shapes, not values. "RL est." means the collar elevation is estimated, not surveyed.

---

## 9. Display setup

Display setup changes **how** a borehole is shown (widgets, tracks and curves). It never changes the geological data.

1. Open **Display setup**.
2. Before experimenting, use **Display actions → Clone display** to work on a copy.
3. Click a widget, then open **Inspector** to change its title, position (X, Y) and size (W, H). **Library** adds widgets and **Explorer** shows the borehole data.
4. **Undo** reverses the last change.
5. **Save** keeps your changes. **Cancel** asks before discarding them.
6. **Reset default** restores the default layout, and **Delete display** removes a cloned display.

![Display setup](/wiki/user-manual/21-display-setup.png)

*Figure 21. Display Editor with the Inspector open on the Borehole Log widget.*

---

## 10. Preferences

Open **Settings → Preferences** to choose how values are displayed for **your** account. Stored data is not changed.

| Setting | Effect |
| --- | --- |
| **Depth unit** (Meter / Feet) | Depth axis, ruler, depth card, tooltips, interval details, lithology/seam labels and Correlation |
| **Hole size unit (caliper)** (mm / cm / inch) | Caliper readings and scale |
| **Density unit** (g/cc / kg/m3) | Density readings and scale |
| Coordinate unit, timezone, date and number format | Dashboard and metadata values |

Choose **Save Preferences**. **Reset Defaults** returns to metres, millimetres and g/cc.

![Preferences](/wiki/user-manual/22-preferences.png)

*Figure 22. Units and Preferences.*

---

## 11. Administration

These screens are for System Admin users.

### Users

**Settings → Users** lists every account with its role, provider, status, failed sign-in count and last sign-in.

- **Create Local User:** enter a username, display name, role and initial password.
- **Edit:** change the details or role.
- **Reset:** set a new password.
- **Deactivate / Activate:** a deactivated user can't sign in.
- A user who enters five wrong passwords shows as **Locked** for a short time.

![Users](/wiki/user-manual/23-users.png)

*Figure 23. Users.*

### Roles and Access Matrix

- **Settings → Roles:** create roles with a stable key, a label and a description.
- **Settings → Access Matrix:** choose a role and tick its permissions: View workspace, Edit interpretation, AI review, Import data, Export data, Mobile capture, Manage users and Manage access. Changes save immediately.

![Access Matrix](/wiki/user-manual/24-access-matrix.png)

*Figure 24. Access Matrix for the Site Geologist role.*

### Quality Rules

**Settings → Quality Rules** controls the validation and AI rules used by **Run validation**.

---

## 12. Field PWA (mobile)

The Field PWA is a phone-friendly app for recording observations at the rig. It works without a connection and sends data when the connection returns.

### 12.1 Sign in

Open `http://<server>:5174/field` on the phone and sign in with your field account.

The three icons at the top are:
- **theme** (light/dark)
- **sync** (refresh and send waiting items)
- **sign out**

![PWA sign-in](/wiki/user-manual/25-pwa-sign-in.png)

*Figure 25. Field PWA sign-in.*

### 12.2 Borehole tab

- **Selected borehole:** choose the hole you are logging. Its code, project/site and depth are shown below.
- **Create borehole:** enter the project code, site code, **borehole code**, depths, coordinates, RL and water level, then choose **Create borehole**. Depths and coordinates must be numbers; otherwise the button stays disabled and a message names the field to fix. If the code already exists, that borehole is opened instead of creating a duplicate, so check the code before you continue.

![PWA borehole tab](/wiki/user-manual/26-pwa-borehole.png)

*Figure 26. Borehole tab: "12O" (letter O) in Total depth is caught before the borehole is created.*

### 12.3 Interval tab

1. Check that the borehole code above the form is correct.
2. Enter **From depth** and **To depth**. To must be deeper than From.
3. Enter the lithology code and label, seam, logged colour, **Recovery** (metres), **Recovery %** and **RQD %**, plus structural features and remarks where known.
4. Add **Runtime parameters** (for example water level or drilling status) with **Add** if needed.
5. Read any red messages. Sync stays disabled until they are fixed (for example "Must be between 0 and 100").
6. Choose **Sync interval**.

![PWA interval](/wiki/user-manual/27-pwa-interval.png)

*Figure 27. Interval entry. Depth fields open the number keypad on a phone.*

> **Tip:** After a sync the next interval starts at the previous To depth, and the other values (recovery, RQD, seam, remarks, runtime parameters) are cleared. Runtime parameters are shown on the web in **Interval details** as *Runtime parameters (field)*.

### 12.4 Working offline

When the connection drops, an amber banner appears: **"Offline: new intervals and photos are saved on this device"**.

- Intervals and photos are saved on the device, and the banner shows how many are **waiting to send**.
- When the connection returns, they are sent automatically in order. The banner reports what was sent and whether the server flagged any validation issues.
- **Keep the app open** while offline, and **don't clear browser data**. That is where waiting items are stored.
- If items are still waiting, the app asks before signing out. Waiting items belong to the user who saved them and are sent only when that user signs in again on this device.

![Offline queue](/wiki/user-manual/28-pwa-offline-queue.png)

*Figure 28. Offline: one interval waiting to send.*

![Reconnected](/wiki/user-manual/29-pwa-reconnected.png)

*Figure 29. Connection back: the interval was sent, and the server flagged a validation issue for review.*

### 12.5 Attachments tab

Choose **Excel**, **LAS**, **PDF**, **Image** or **Camera** to upload a file for the selected borehole. Camera opens the phone's rear camera. Uploaded files are listed with their type and status.

For a corebox photo, enter **Photo depth From/To** first (optional). A file that does not match the button, such as a text file under LAS, is refused with a message.

![PWA attachments](/wiki/user-manual/30-pwa-attachments.png)

*Figure 30. Attachments: photo depth fields at the top, and photos listed as linked core images.*

### 12.6 What the central team sees

Field uploads appear in the borehole's **Import → Source Queue** as *uploaded*, and field intervals appear under **Mobile Submissions**. A central user must **Process** and **Merge** the Excel, LAS and PDF files. Photos become coreboxes straight away, at the depth entered in the PWA or as *depth not mapped*. Field intervals show in the Workbench with the stage *field submitted*, ready for review.

![Field files in the central queue](/wiki/user-manual/31-central-field-files.png)

*Figure 31. Field uploads and submissions in the central Import Center.*

![Field data in the Workbench](/wiki/user-manual/32-central-field-workbench.png)

*Figure 32. Field data in the Workbench: the photo is Corebox 1 in the Core Images track, and Depth Metadata shows the runtime parameters entered on the phone. Validation flags the overlap for review.*

---

## 13. Current limitations

This build is a proof of concept. Be aware of the following:

- **Large operations take a few seconds:** merging a large LAS file takes about 15–20 seconds (a progress note is shown), and opening many boreholes in Correlation shows "Loading N of M boreholes…" while it works.
- **Run validation and Approve for export take up to about 30 seconds** on large boreholes, and imports do not run validation by themselves. Run it after each import.
- **Corebox photos are uploaded one at a time.** A photo uploaded without a depth shows as *depth not mapped*, and its depth can't be set later yet. Uploading the same photo twice creates two coreboxes.
- **Choose a borehole, then wait a moment** before choosing Open Workbench. Clicking straight away can open the previously selected borehole.
- The language and notification buttons in the top bar are not active yet.
- **Not yet tested:** installing the PWA on a phone, camera capture on a device and offline restart.

---

## 14. Quick troubleshooting

| Problem | What to do |
| --- | --- |
| Can't find a borehole on the dashboard | Page through Active Boreholes with Next, or pick it in Workspace Setup. |
| Imported curves don't show | Check the borehole's total depth and the Curve Catalog. Reload the Workbench. |
| A ⚠ appears next to a unit | The values don't match the unit label. Check the source file. |
| "Approved final" can't be generated | Approve the borehole first (Export → Approve for export). |
| Approval refused | Fix the validation errors listed under Readiness, then approve again. |
| Upload refused with a red message | The file doesn't match the source type. Choose the right type or file. |
| Import shows FAILED | Read the reason in Parse preview. Fix the file or create a template. |
| Readiness shows 0 warnings right after an import | Validation hasn't run yet. Choose Run validation in the Workbench. |
| The wrong borehole opened | Choose the borehole again, wait a moment, then choose Open Workbench. |
| Account locked | Wait a few minutes, or ask an administrator to reset the password. |
| PWA shows items waiting | Stay connected. Items send automatically; use the sync icon to retry. |
| The map is blank | The map tiles need internet access. Borehole data still works without them. |
