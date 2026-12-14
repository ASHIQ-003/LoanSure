const GSTIN_REGEX = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$/;
const GSTIN_CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";

export interface GstinValidationResult {
  present: boolean;
  normalized: string | null;
  validFormat: boolean;
  validChecksum: boolean;
  stateCode: string | null;
  isTamilNadu: boolean;
  label: string;
}

function computeGstinChecksum(first14: string): string {
  let factor = 1;
  let sum = 0;
  const mod = GSTIN_CHARSET.length;
  for (let i = 0; i < first14.length; i += 1) {
    const codePoint = GSTIN_CHARSET.indexOf(first14[i]);
    if (codePoint < 0) return "";
    let addend = factor * codePoint;
    factor = factor === 2 ? 1 : 2;
    addend = Math.floor(addend / mod) + (addend % mod);
    sum += addend;
  }
  const remainder = sum % mod;
  const checkCodePoint = (mod - remainder) % mod;
  return GSTIN_CHARSET[checkCodePoint];
}

/**
 * Validates Indian 15-character GSTIN format & mod-36 checksum.
 * Note: Format/checksum validation does not query the live GSTN portal.
 */
export function validateGstin(raw?: string | null): GstinValidationResult {
  const normalized = (raw || "").trim().toUpperCase().replace(/\s+/g, "");
  if (!normalized) {
    return {
      present: false,
      normalized: null,
      validFormat: false,
      validChecksum: false,
      stateCode: null,
      isTamilNadu: false,
      label: "GSTIN Not Detected",
    };
  }

  const validFormat = GSTIN_REGEX.test(normalized);
  if (!validFormat) {
    return {
      present: true,
      normalized,
      validFormat: false,
      validChecksum: false,
      stateCode: null,
      isTamilNadu: false,
      label: "Invalid GSTIN Format",
    };
  }

  const expectedCheck = computeGstinChecksum(normalized.slice(0, 14));
  const validChecksum = expectedCheck === normalized[14];
  const stateCode = normalized.slice(0, 2);
  const isTamilNadu = stateCode === "33";

  let label = validChecksum ? "Valid GSTIN Format" : "GSTIN Checksum Mismatch";
  if (validChecksum && isTamilNadu) {
    label = "Valid TN GSTIN (33)";
  }

  return {
    present: true,
    normalized,
    validFormat,
    validChecksum,
    stateCode,
    isTamilNadu,
    label,
  };
}
