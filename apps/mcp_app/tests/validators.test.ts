import { describe, expect, it } from "vitest";
import { validateSearchForm } from "../src/utils/validators";

describe("Validators", () => {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().split("T")[0];

  it("validates valid search inputs successfully", () => {
    const res = validateSearchForm("Erode", "Chennai", tomorrow);
    expect(res.isValid).toBe(true);
    expect(Object.keys(res.errors).length).toBe(0);
  });

  it("rejects empty origin station", () => {
    const res = validateSearchForm("", "Chennai", tomorrow);
    expect(res.isValid).toBe(false);
    expect(res.errors.source).toBeDefined();
  });

  it("rejects identical origin and destination", () => {
    const res = validateSearchForm("Erode", "erode", tomorrow);
    expect(res.isValid).toBe(false);
    expect(res.errors.destination).toContain("cannot be the same");
  });

  it("rejects past journey dates", () => {
    const yesterday = new Date(Date.now() - 86400000).toISOString().split("T")[0];
    const res = validateSearchForm("Erode", "Chennai", yesterday);
    expect(res.isValid).toBe(false);
    expect(res.errors.journeyDate).toContain("cannot be in the past");
  });

  it("rejects dates exceeding 120 days advance booking limit", () => {
    const futureDate = new Date();
    futureDate.setDate(futureDate.getDate() + 130);
    const dateStr = futureDate.toISOString().split("T")[0];

    const res = validateSearchForm("Erode", "Chennai", dateStr);
    expect(res.isValid).toBe(false);
    expect(res.errors.journeyDate).toContain("cannot exceed 120 days");
  });
});
