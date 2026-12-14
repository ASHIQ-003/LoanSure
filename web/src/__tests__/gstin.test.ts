import { describe, it, expect } from "vitest";
import { validateGstin } from "@/lib/gstin";

describe("Indian GSTIN Validator", () => {
  it("handles missing or empty GSTIN", () => {
    const res = validateGstin(null);
    expect(res.present).toBe(false);
    expect(res.validFormat).toBe(false);
    expect(res.label).toBe("GSTIN Not Detected");
  });

  it("rejects malformed GSTIN", () => {
    const res = validateGstin("12345");
    expect(res.present).toBe(true);
    expect(res.validFormat).toBe(false);
    expect(res.label).toBe("Invalid GSTIN Format");
  });

  it("identifies Tamil Nadu state code 33 and validates checksum", () => {
    // Construct a valid 15-char TN GSTIN using the mod-36 check digit for 33AABCU9603R1Z
    const charset = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    const base = "33AABCU9603R1Z";
    let factor = 1;
    let sum = 0;
    for (let i = 0; i < base.length; i += 1) {
      const cp = charset.indexOf(base[i]);
      let addend = factor * cp;
      factor = factor === 2 ? 1 : 2;
      addend = Math.floor(addend / 36) + (addend % 36);
      sum += addend;
    }
    const check = charset[(36 - (sum % 36)) % 36];
    const validTnGstin = `${base}${check}`;

    const res = validateGstin(validTnGstin);
    expect(res.validFormat).toBe(true);
    expect(res.validChecksum).toBe(true);
    expect(res.isTamilNadu).toBe(true);
    expect(res.label).toBe("Valid TN GSTIN (33)");

    // Flip last character to break checksum
    const badCheck = check === "0" ? "1" : "0";
    const badRes = validateGstin(`${base}${badCheck}`);
    expect(badRes.validFormat).toBe(true);
    expect(badRes.validChecksum).toBe(false);
    expect(badRes.label).toBe("GSTIN Checksum Mismatch");
  });
});
