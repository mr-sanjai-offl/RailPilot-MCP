import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AvailabilityPanel } from "../src/components/AvailabilityPanel";
import { Availability, TrainResult } from "../src/mcp/types";

describe("AvailabilityPanel Component", () => {
  const sampleTrain: TrainResult = {
    train_number: "12674",
    train_name: "Cheran Superfast Express",
    source: "ED",
    destination: "MAS",
    departure: "22:50",
    arrival: "07:00",
    duration_minutes: 490,
  };

  const sampleAvailability: Availability = {
    train_number: "12674",
    journey_date: "2026-12-25",
    travel_class: "3A",
    quota: "GENERAL",
    status: "AVAILABLE",
    available_count: 42,
    fare: 850.0,
  };

  it("renders selected train summary, availability status, and fare", () => {
    render(
      <AvailabilityPanel
        train={sampleTrain}
        availability={sampleAvailability}
        selectedClass="3A"
        selectedQuota="GENERAL"
        onUpdateClassQuota={vi.fn()}
        onProceedToPassengers={vi.fn()}
        onChangeTrain={vi.fn()}
      />
    );

    expect(screen.getByText("Cheran Superfast Express")).toBeInTheDocument();
    expect(screen.getByText(/AVAILABLE \(42\)/i)).toBeInTheDocument();
    expect(screen.getByText("₹850.00")).toBeInTheDocument();
  });

  it("allows switching class and triggers update callback", () => {
    const onUpdate = vi.fn();
    render(
      <AvailabilityPanel
        train={sampleTrain}
        availability={sampleAvailability}
        selectedClass="3A"
        selectedQuota="GENERAL"
        onUpdateClassQuota={onUpdate}
        onProceedToPassengers={vi.fn()}
        onChangeTrain={vi.fn()}
      />
    );

    const class2ABtn = screen.getByRole("button", { name: "2A" });
    fireEvent.click(class2ABtn);
    expect(onUpdate).toHaveBeenCalledWith("2A", "GENERAL");
  });

  it("calls onProceedToPassengers when continue button is clicked", () => {
    const onProceed = vi.fn();
    render(
      <AvailabilityPanel
        train={sampleTrain}
        availability={sampleAvailability}
        selectedClass="3A"
        selectedQuota="GENERAL"
        onUpdateClassQuota={vi.fn()}
        onProceedToPassengers={onProceed}
        onChangeTrain={vi.fn()}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /Continue to Passenger Selection/i }));
    expect(onProceed).toHaveBeenCalled();
  });
});
