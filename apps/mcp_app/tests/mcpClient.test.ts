import { describe, expect, it } from "vitest";
import { MockMcpClient } from "../src/mcp/client";
import { McpToolService } from "../src/mcp/tools";

describe("MCP Client and Tools Service", () => {
  const client = new MockMcpClient();
  const service = new McpToolService(client);
  const tomorrow = new Date(Date.now() + 86400000).toISOString().split("T")[0];

  it("fetches service status from railpilot_status", async () => {
    const res = await service.getStatus();
    expect(res.status).toBe("ok");
    if (res.status === "ok") {
      expect(res.data.service).toBe("railpilot");
      expect(res.data.status).toBe("ready");
    }
  });

  it("searches trains and returns deterministic mock routes", async () => {
    const res = await service.searchTrains({
      source: "ED",
      destination: "MAS",
      journey_date: tomorrow,
    });
    expect(res.status).toBe("ok");
    if (res.status === "ok") {
      expect(res.data.trains.length).toBeGreaterThan(0);
      expect(res.data.trains[0].train_number).toBe("12674");
      expect(res.data.trains[0].train_name).toContain("Cheran");
    }
  });

  it("returns error for unknown station", async () => {
    const res = await service.searchTrains({
      source: "UNKNOWN_XYZ",
      destination: "MAS",
      journey_date: tomorrow,
    });
    expect(res.status).toBe("error");
    if (res.status === "error") {
      expect(res.error.code).toBe("STATION_NOT_FOUND");
    }
  });

  it("retrieves seat availability", async () => {
    const res = await service.getAvailability({
      train_number: "12674",
      journey_date: tomorrow,
      travel_class: "3A",
      quota: "GENERAL",
    });
    expect(res.status).toBe("ok");
    if (res.status === "ok") {
      expect(res.data.availability.status).toBe("AVAILABLE");
      expect(res.data.availability.available_count).toBe(42);
      expect(res.data.availability.fare).toBe(850.0);
    }
  });

  it("retrieves passenger profiles for a user", async () => {
    const res = await service.getPassengers({ user_id: "test-user-id" });
    expect(res.status).toBe("ok");
    if (res.status === "ok") {
      expect(res.data.passengers.length).toBe(3);
      expect(res.data.passengers[0].name).toBe("Ravi Kumar");
    }
  });
});
