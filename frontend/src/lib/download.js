/**
 * Saves a Blob in the browser under `fileName` (CSV exports, vault files).
 * @param {Blob} blob file content
 * @param {string} fileName suggested file name
 */
export function saveBlob(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
}
