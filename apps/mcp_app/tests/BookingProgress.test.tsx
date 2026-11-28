import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { BookingProgress } from "../src/components/BookingProgress";

describe("BookingProgress Component", () => {
  it("highlights current step and marks completed steps", () => {
    render(
      <BookingProgress
        currentStep="PASSENGERS"
        workflowState="TRAIN_SELECTED"
      />
    );

    // Search, Trains, Availability should be completed
    const completedCircles = screen.getAllByText("✓");
    expect(completedCircles.length).toBe(3);

    // Passengers should be the current active step
    const currentStep = screen.getByRole("listitem", { current: "step" });
    expect(currentStep).toHaveTextContent("Passengers");

    // Engine state displayed
    expect(screen.getByText("Train Selected")).toBeInTheDocument();
  });
});
