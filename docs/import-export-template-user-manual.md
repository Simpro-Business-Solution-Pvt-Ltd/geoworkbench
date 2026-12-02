# Import, Merge, And Export Templates

This page is for admin/product users who configure project templates. Geologists can use the saved templates without editing JSON.

## UAT Position

This build is ready for controlled UAT and stakeholder exploration of the import, merge, and export workflow. The goal is to let users experience the flow and provide refinement suggestions.

Known UAT caveats:

- UI/UX is still being refined and should be treated as a working product preview, not final visual design.
- Import/export templates show a readable mapping preview and remain editable through technical JSON for this phase.
- Import merge preview is functional but not yet a full visual impact report.
- Export readiness is a quality checklist, not a second-user approval workflow.
- Minex-specific export needs the customer's exact target import template before finalization.
- Geophysical PDF import should be treated as an evidence/digitization aid; LAS/CSV remains the preferred raw curve source.

## Import Flow

Uploads are checked before they are stored: the file extension and its content must match the chosen source type (Excel/CSV, LAS, PDF or image). A mismatch is refused with a message such as *"notes.txt" is not an Excel workbook …*, and nothing is added to the Source Queue.

1. Open **Import Center**.
2. Register or upload a source file.
3. Click **Process** to detect/profile the file.
4. Click a template to review or edit its mapping.
5. Click **Merge** and confirm the merge options.

The mapping preview reads the saved template and shows the route from source columns or curve mnemonics into GeoWorkbench's canonical borehole model. The JSON editor remains available for admin users who need to change column letters, curve aliases, or template metadata during UAT.

## Import Template Editing

Each import template stores a mapping JSON. The common examples are:

### Excel Lithology Template

```json
{
  "template_key": "ctsj_descriptive_v1",
  "data_start_row": 9,
  "lithology": {
    "from_depth": "F",
    "thickness": "G",
    "recovery": "H",
    "lithology_code": "I",
    "rqd_percent": "M",
    "structural_features": "N",
    "core_dip": "O",
    "seam_name": "P",
    "remark": "Q"
  }
}
```

Extra fields can be mapped into interval attributes by using an agreed field name in the mapping. Frequently used fields can later become first-class columns.

Imported interval rows are tagged with provenance metadata such as `data_stage`, `stage_source_type`, and `stage_source_name`. The current Excel import stage is `raw_imported` unless a customer-specific corrected-data template explicitly changes that behavior in a later release.

### LAS Template

```json
{
  "depth": "DEPT",
  "curves": ["GR", "NGAM", "RES", "RHOB", "CAL"],
  "curve_dictionary": {
    "gamma": ["NG", "NGAM", "GR", "GAMMA", "CGR", "SGR"],
    "resistivity": ["RS", "RES", "RESD", "RESS", "HRD", "16N", "64N"],
    "point_resistance": ["PR", "SPR"],
    "density": ["DENS", "DEN", "RHOB", "LSD"]
  },
  "alias_policy": "map_common_mnemonics"
}
```

LAS import preserves all valid samples. Display optimization can be added later without dropping source data.

The curve dictionary is used to classify source mnemonics into canonical families for display, analytics, validation, and export. Unknown mnemonics are still imported as curves and are shown as unmapped until an admin updates the template/dictionary.

Imported curves keep the source mnemonic, source filename, and data stage in curve metadata so export templates and future analytics can separate LAS curves from PDF-digitized or derived/demo curves.

**Units on LAS import (December 2026).** Depths are always stored in metres; a LAS file indexed in feet (`DEPT.FT` or `STRT.FT`) is converted. Curve values are converted to one canonical unit per family:

| Family | Stored unit | Accepted spellings |
| --- | --- | --- |
| Density | g/cc | G/CC, GM/CC, G\CC, G/CM3, KG/M3 (÷1000) |
| Caliper | mm | MM, CM (×10), IN / INCH (×25.4) |
| Resistivity | ohm.m | OHMM, OHM.M, OHM-M |
| Point resistance | ohm | OHM, OHMS |
| SP | mV | MV, V (×1000) |
| Natural gamma | API or cps | Kept as logged; they cannot be converted |

The source unit and factor are kept in the curve metadata. Values that do not fit their unit (for example caliper values typical of inches under an MM label) are imported unchanged and flagged with a ⚠ in the workbench. If a borehole's total depth is 0, the import sets it from the log.

## Merge Choices

### Excel / Interval Sources

- **Replace overlapping depth range**: removes existing interpreted intervals in the selected depth range, then inserts the incoming intervals.
- **Append only new depth rows**: inserts incoming rows only where they do not overlap existing intervals.

Use replace when a corrected interval section arrives. Use append when field data arrives in new depth ranges.

### LAS / PDF Curve Sources

- **Replace curves with same key**: replaces existing curves such as `gamma` or `resistivity` when the incoming source has the same curve key.
- **Append only new curves**: creates curves that do not already exist and skips duplicate curve keys.

Use replace when a better or corrected LAS arrives. Use append when the source contains additional curves.

### Images

Images are stored as source files and, since December 2026, also become core images straight away (Coreboxes count, image track, corebox viewer). A depth can be given at upload in the field PWA; otherwise the image is listed as "depth not mapped". Core-strip processing (rock lanes) is still a separate step.

## Export Flow

1. Open **Export Center**.
2. Choose format: corrected Excel, corrected CSV, curve LAS, or curve CSV.
3. Choose the export template.
4. Edit the template if needed.
5. Review readiness checks.
6. Generate and download.

The export mapping preview shows the route from canonical model fields into output columns or sections. The backend uses the selected export template when generating files; the preview is not a separate display-only setting.

Export is permission-driven in this UAT build. A user with export access (`export.manage`) can generate draft-stage exports directly. The **approved final** stage is only available after **Approve for export** (refused while validation errors remain), and correcting any interval afterwards withdraws the approval. Downloads need a signed-in user with export access. Readiness checks highlight quality issues, warnings, source availability, curve availability, and open AI/rule suggestions so the user can decide whether the package is fit for handover.

The generated export job should be treated as the audit point: it records what was exported, using which format/template and scope. The job summary includes requested correction stage, depth range, selected sections, export profile, source evidence counts, data-stage counts for exported intervals/curves, readiness checks, and output row/curve counts. A future production workflow can add maker-checker approval, stakeholder notifications, and export lock rules if the customer requires stronger governance.

## Export Template Editing

Export templates map canonical fields to output columns or sections.
The selected export template is used by the backend when generating the export file.

In Export Center, open the **Export Field Mapping** panel and use **New Template** or **Edit Template**. The visual builder covers the normal workflow, so no JSON editing is required:

1. **Output fields (lithology Excel/CSV):** pick each source field from the grouped exportable field list (units shown where they apply), set the output column name, and order columns with Up/Down. Add or remove columns as needed. A new template starts from the standard Reliance column set, including Remarks.
2. **Curves (LAS/CSV):** choose which curves to write; leave the list empty to export every curve on the borehole.
3. **JSON tab (advanced):** the raw mapping is still available for advanced use, and changes carry over between the Builder and JSON tabs.

Validation blocks saving an unnamed template, empty or unknown source fields, and duplicate output names. Saving creates or updates the template; **Duplicate** starts a new template from an existing one; **Archive** takes a template out of normal use without deleting it. Built-in templates are read-only, so use Duplicate to create a variant.

Example of the stored mapping:

```json
{
  "sheet": "Corrected Lithology",
  "columns": [
    { "source": "borehole.code", "target": "Borehole" },
    { "source": "lithology.from_depth", "target": "From Depth" },
    { "source": "lithology.to_depth", "target": "To Depth" },
    { "source": "lithology.lithology_code", "target": "Lithology Code" },
    { "source": "lithology.remark", "target": "Remarks" }
  ]
}
```

## Supported Formats For First Phase

- Excel import/export for lithology intervals.
- CSV export for lithology intervals and curves.
- LAS import/export for curves.
- Geophysical PDF import for extracting curves when LAS is unavailable.

PDF export/reporting and Minex-specific templates should be added after receiving the customer’s exact target format.

## Working Without A Minex Template

Until the customer provides the exact Minex import template, use the default corrected Excel/CSV exports as an interchange layer:

1. Export corrected lithology to Excel or CSV.
2. Confirm required columns for their Minex workflow: borehole code, from depth, to depth, lithology code, seam, recovery, RQD, remarks.
3. Rename/reorder columns in an export template to match the expected Minex import sheet or CSV.
4. Save that export template and reuse it for future boreholes.

For geophysical curves, use LAS export. The LAS export template can restrict curves by adding:

```json
{
  "curves": ["gamma", "resistivity", "density"],
  "curve_dictionary": {
    "gamma": ["NGAM", "GR", "GAMMA"],
    "resistivity": ["RES", "RS"],
    "density": ["DENS", "RHOB"]
  }
}
```

The LAS file is LAS 2.0 with `STRT`, `STOP`, `STEP` (0 when sample spacing is irregular), `NULL -999.25`, `COMP`, `WELL`, `FLD` and `DATE` in the well section. Values keep six decimals, and depths are in metres. SPR (single point resistance) belongs to the point resistance family (ohm), not resistivity.

If `curves` is omitted or empty, all curves stored for the borehole are exported.
