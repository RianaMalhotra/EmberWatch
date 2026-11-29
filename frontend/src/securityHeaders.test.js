import { describe, expect, it } from "vitest";
import config from "../vercel.json";

// Sprint 7 (#59): headers Vercel adds to every page. Content-Security-Policy is
// intentionally not set here yet: see "Known limitations" in
// docs/security-privacy-hardening.md.
const headers = Object.fromEntries(config.headers.find((rule) => rule.source === "/(.*)").headers.map((h) => [h.key, h.value]));

describe("vercel.json security headers", () => {
  it("stops MIME sniffing and framing", () => {
    expect(headers["X-Content-Type-Options"]).toBe("nosniff");
    expect(headers["X-Frame-Options"]).toBe("DENY");
  });

  it("allows location only for this site, which the report form needs", () => {
    expect(headers["Permissions-Policy"]).toMatch(/geolocation=\(self\)/);
    expect(headers["Permissions-Policy"]).toMatch(/camera=\(\)/);
    expect(headers["Permissions-Policy"]).toMatch(/microphone=\(\)/);
  });

  it("does not send the full page address to other sites", () => {
    expect(headers["Referrer-Policy"]).toBe("strict-origin-when-cross-origin");
  });
});
