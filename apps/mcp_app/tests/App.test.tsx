import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { MockMcpClient } from "../src/mcp/client";
import { McpToolService } from "../src/mcp/tools";

describe("App End-to-End Workflow Flow", () => {
  it("progresses smoothly from Search to Trains, Availability, Passengers, Review, Confirmation, and Handoff", async () => {
    const mockClient = new MockMcpClient();
    const toolService = new McpToolService(mockClient);

    render(<App toolService={toolService} />);

    // 1. Initial State: AppShell and SearchForm
    expect(screen.getByText("RailPilot MCP")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Search Trains/i })).toBeInTheDocument();

    // 2. Click Search Trains
    fireEvent.click(screen.getByRole("button", { name: /Search Trains/i }));

    // 3. Trains list should appear
    await waitFor(() => {
      expect(screen.getByText("Cheran Superfast Express")).toBeInTheDocument();
    });

    // 4. Select train 12674
    const selectButtons = screen.getAllByRole("button", { name: /Select Train/i });
    fireEvent.click(selectButtons[0]);

    // 5. Availability panel appears
    await waitFor(() => {
      expect(screen.getByText(/AVAILABLE \(42\)/i)).toBeInTheDocument();
    });

    // 6. Proceed to Passengers
    const toPassengersBtn = screen.getByRole("button", { name: /Continue to Passenger Selection/i });
    fireEvent.click(toPassengersBtn);

    // 7. Passenger list appears
    await waitFor(() => {
      expect(screen.getByText("Ravi Kumar")).toBeInTheDocument();
    });

    // Select first passenger
    const p1 = screen.getByText("Ravi Kumar").closest(".passenger-row");
    if (p1) fireEvent.click(p1);

    // Confirm passengers and proceed to Review
    const toReviewBtn = screen.getByRole("button", { name: /Continue to Review/i });
    fireEvent.click(toReviewBtn);

    // 8. Review Screen
    await waitFor(() => {
      expect(screen.getByText("Booking Summary")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Prepare Booking \(Validate\)/i })).toBeInTheDocument();
    });

    // 9. Prepare Booking
    fireEvent.click(screen.getByRole("button", { name: /Prepare Booking \(Validate\)/i }));

    // 10. Confirmation screen
    await waitFor(() => {
      expect(screen.getByText("Confirm Booking Intent")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Confirm Booking Handoff/i })).toBeInTheDocument();
    });

    // 11. Confirm Handoff
    fireEvent.click(screen.getByRole("button", { name: /Confirm Booking Handoff/i }));

    // 12. Handoff screen
    await waitFor(() => {
      expect(screen.getByText(/Ready for Booking Handoff/i)).toBeInTheDocument();
      expect(screen.getByText(/Next Steps \(Human-in-the-Loop\)/i)).toBeInTheDocument();
    });
  });
});
