import { describe, expect, it } from "vitest";
import {
  formatCurrency,
  formatDate,
  formatDuration,
  formatState,
  getUserFriendlyErrorMessage,
} from "../src/utils/formatters";

describe("Formatters", () => {
  it("formats duration into hours and minutes", () => {
    expect(formatDuration(490)).toBe("8h 10m");
    expect(formatDuration(60)).toBe("1h");
    expect(formatDuration(45)).toBe("45m");
    expect(formatDuration(0)).toBe("0m");
    expect(formatDuration(-10)).toBe("0m");
  });

  it("formats currency in Indian Rupees format", () => {
    expect(formatCurrency(850)).toBe("₹850.00");
    expect(formatCurrency(12500)).toBe("₹12,500.00");
    expect(formatCurrency(0)).toBe("₹0.00");
    expect(formatCurrency(null)).toBe("—");
    expect(formatCurrency(undefined)).toBe("—");
  });

  it("formats ISO date to human readable string", () => {
    const formatted = formatDate("2026-12-25");
    expect(formatted).toContain("2026");
    expect(formatted).toContain("25");
  });

  it("formats workflow state into title case", () => {
    expect(formatState("TRAIN_SELECTED")).toBe("Train Selected");
    expect(formatState("BOOKING_HANDOFF")).toBe("Booking Handoff");
    expect(formatState("IDLE")).toBe("Idle");
  });

  it("provides user friendly error messages for known backend error codes", () => {
    expect(getUserFriendlyErrorMessage("STATION_NOT_FOUND")).toContain(
      "Station not found"
    );
    expect(getUserFriendlyErrorMessage("TRAIN_NOT_FOUND")).toContain(
      "The requested train was not found"
    );
    expect(getUserFriendlyErrorMessage("UNAUTHORIZED_RESOURCE")).toContain(
      "Access denied"
    );
    expect(getUserFriendlyErrorMessage("INVALID_STATE_TRANSITION")).toContain(
      "Action rejected"
    );
    expect(
      getUserFriendlyErrorMessage("UNKNOWN_CODE", "Custom raw error")
    ).toBe("Custom raw error");
  });
});
