import { useState } from "react";

import { apiErrorMessage, downloadExportJob } from "../../api/client";

/** Download button for an export job; sends the sign-in token with the request. */
export function ExportDownloadButton({ jobId, fileName }: { jobId: number; fileName?: string | null }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  return (
    <>
      <button
        type="button"
        className="download-link"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          setError(null);
          try {
            await downloadExportJob(jobId, fileName);
          } catch (caught) {
            setError(apiErrorMessage(caught));
          } finally {
            setBusy(false);
          }
        }}
      >
        {busy ? "Downloading..." : "Download"}
      </button>
      {error && <small className="export-message error">{error}</small>}
    </>
  );
}
