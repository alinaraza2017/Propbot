/** Display of the RFP processing states of Figure 3.49 (FR-1.7, USE-4). */
export const PARSE_STATUSES = Object.freeze({
  uploaded: { label: "Uploaded", tone: "gray", progress: 5 },
  parsing: { label: "Classifying", tone: "amber", progress: 30 },
  classified: { label: "Extracting", tone: "amber", progress: 70 },
  extracted: { label: "Parsed", tone: "green", progress: 100 },
  failed: { label: "Failed", tone: "red", progress: 100 },
});

/** True while the server is still working on the RFP. */
export function isParsing(status) {
  return status === "uploaded" || status === "parsing" || status === "classified";
}

/** Whole seconds between two ISO timestamps, or null when one is missing. */
export function secondsBetween(startIso, endIso) {
  if (!startIso || !endIso) return null;
  return Math.max(0, Math.round((new Date(endIso) - new Date(startIso)) / 1000));
}
