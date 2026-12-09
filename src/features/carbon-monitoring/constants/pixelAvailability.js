/**
 * Plain-language reason a pixel has no live observation, from the /api/carbon/pixel-inspect outcome.
 * The route answers 503 when Copernicus credentials are missing or rejected, 502 when no cloud-free
 * Sentinel-2 pixel exists for the window, and 400 for invalid coordinates.
 *
 * @param {{ status?: number, detail?: string | null } | null | undefined} outcome
 * @returns {string}
 */
export function describePixelUnavailable(outcome) {
  const status = outcome?.status ?? 0;
  if (status === 503) {
    return 'Live satellite inspection is not configured on this deployment (Copernicus credentials missing or rejected).';
  }
  if (status === 502) {
    return 'Copernicus returned no cloud-free Sentinel-2 pixels for this location in the search window.';
  }
  if (status === 400) {
    return 'The coordinates were rejected as invalid.';
  }
  if (status === 0) {
    return 'The inspection service could not be reached.';
  }
  return `The inspection service returned an error (HTTP ${status}).`;
}
