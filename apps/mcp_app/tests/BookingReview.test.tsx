import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { BookingReview } from "../src/components/BookingReview";
import { Availability, BookingContext, Passenger, TrainResult } from "../src/mcp/types";

describe("BookingReview Component", () => {
  const sampleTrain: TrainResult = {
    train_number: "12674",
    train_name: "Cheran Express",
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

  const samplePassengers: Passenger[] = [
    { id: "p1", name: "Ravi Kumar", age: 34, gender: "M" },
    { id: "p2", name: "Ananya Sharma", age: 29, gender: "F" },
  ];

  const sampleContext: BookingContext = {
    booking_id: "book-12345",
    workflow_state: "PASSENGERS_READY",
    journey_date: "2026-12-25",
    source: "ED",
    destination: "MAS",
    train_number: "12674",
    fare: 850.0,
  };

  it("renders review state with summary and prepare button", () => {
    const onPrepare = vi.fn();
    render(
      <BookingReview
        step="REVIEW"
        train={sampleTrain}
        availability={sampleAvailability}
        passengers={samplePassengers}
        selectedPassengerIds={["p1", "p2"]}
        bookingContext={sampleContext}
        onPrepareBooking={onPrepare}
        onConfirmHandoff={vi.fn()}
        onBackToPassengers={vi.fn()}
        onReset={vi.fn()}
      />
    );

    expect(screen.getByText("Booking Summary")).toBeInTheDocument();
    expect(screen.getByText("₹1,700.00")).toBeInTheDocument(); // 850 * 2
    expect(screen.getByText(/Ravi Kumar, Ananya Sharma/i)).toBeInTheDocument();

    const prepareBtn = screen.getByRole("button", { name: /Prepare Booking \(Validate\)/i });
    fireEvent.click(prepareBtn);
    expect(onPrepare).toHaveBeenCalled();
  });

  it("renders missing fields alert when incomplete", () => {
    render(
      <BookingReview
        step="REVIEW"
        train={sampleTrain}
        availability={sampleAvailability}
        passengers={samplePassengers}
        selectedPassengerIds={["p1"]}
        bookingContext={sampleContext}
        missingFields={["passenger_ids"]}
        onPrepareBooking={vi.fn()}
        onConfirmHandoff={vi.fn()}
        onBackToPassengers={vi.fn()}
        onReset={vi.fn()}
      />
    );

    expect(screen.getByText(/Incomplete Booking:/i)).toBeInTheDocument();
    expect(screen.getByText(/passenger_ids/i)).toBeInTheDocument();
  });

  it("renders confirmation step and requires explicit confirmation", () => {
    const onConfirm = vi.fn();
    render(
      <BookingReview
        step="CONFIRMATION"
        train={sampleTrain}
        availability={sampleAvailability}
        passengers={samplePassengers}
        selectedPassengerIds={["p1"]}
        bookingContext={{ ...sampleContext, workflow_state: "REVIEW" }}
        onPrepareBooking={vi.fn()}
        onConfirmHandoff={onConfirm}
        onBackToPassengers={vi.fn()}
        onReset={vi.fn()}
      />
    );

    expect(screen.getByText("Confirm Booking Intent")).toBeInTheDocument();
    const confirmBtn = screen.getByRole("button", { name: /Confirm Booking Handoff/i });
    fireEvent.click(confirmBtn);
    expect(onConfirm).toHaveBeenCalled();
  });

  it("renders final handoff screen with compliance guidance", () => {
    const onReset = vi.fn();
    render(
      <BookingReview
        step="HANDOFF"
        train={sampleTrain}
        availability={sampleAvailability}
        passengers={samplePassengers}
        selectedPassengerIds={["p1"]}
        bookingContext={{ ...sampleContext, workflow_state: "BOOKING_HANDOFF" }}
        onPrepareBooking={vi.fn()}
        onConfirmHandoff={vi.fn()}
        onBackToPassengers={vi.fn()}
        onReset={onReset}
      />
    );

    expect(screen.getByText(/Ready for Booking Handoff/i)).toBeInTheDocument();
    expect(screen.getByText("book-12345")).toBeInTheDocument();
    expect(screen.getByText(/Next Steps \(Human-in-the-Loop\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Start Another Search/i }));
    expect(onReset).toHaveBeenCalled();
  });
});
