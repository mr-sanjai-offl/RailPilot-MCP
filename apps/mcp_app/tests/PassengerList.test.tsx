import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { PassengerList } from "../src/components/PassengerList";
import { Passenger } from "../src/mcp/types";

describe("PassengerList Component", () => {
  const samplePassengers: Passenger[] = [
    {
      id: "p1",
      name: "Ravi Kumar",
      age: 34,
      gender: "M",
      berth_preference: "LOWER",
    },
    {
      id: "p2",
      name: "Ananya Sharma",
      age: 29,
      gender: "F",
      berth_preference: "SIDE_LOWER",
    },
  ];

  it("renders empty state when passenger array is empty", () => {
    const onBack = vi.fn();
    render(
      <PassengerList
        passengers={[]}
        selectedPassengerIds={[]}
        onTogglePassenger={vi.fn()}
        onProceedToReview={vi.fn()}
        onBackToAvailability={onBack}
      />
    );

    expect(screen.getByText(/No saved passengers available/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Back to Availability/i }));
    expect(onBack).toHaveBeenCalled();
  });

  it("renders passenger rows and allows toggling selection", () => {
    const onToggle = vi.fn();
    render(
      <PassengerList
        passengers={samplePassengers}
        selectedPassengerIds={["p1"]}
        onTogglePassenger={onToggle}
        onProceedToReview={vi.fn()}
        onBackToAvailability={vi.fn()}
      />
    );

    expect(screen.getByText("Ravi Kumar")).toBeInTheDocument();
    expect(screen.getByText("Ananya Sharma")).toBeInTheDocument();
    expect(screen.getByText("1 selected")).toBeInTheDocument();

    const row2 = screen.getByText("Ananya Sharma").closest(".passenger-row");
    expect(row2).toBeInTheDocument();
    if (row2) fireEvent.click(row2);
    expect(onToggle).toHaveBeenCalledWith("p2");
  });

  it("disables continue button if 0 passengers are selected", () => {
    render(
      <PassengerList
        passengers={samplePassengers}
        selectedPassengerIds={[]}
        onTogglePassenger={vi.fn()}
        onProceedToReview={vi.fn()}
        onBackToAvailability={vi.fn()}
      />
    );

    const continueBtn = screen.getByRole("button", { name: /Continue to Review/i });
    expect(continueBtn).toBeDisabled();
  });
});
