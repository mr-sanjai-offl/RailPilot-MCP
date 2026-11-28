import React from "react";
import { Availability, BookingContext, Passenger, TrainResult } from "../mcp/types";
import { formatCurrency, formatDate, formatState } from "../utils/formatters";

interface BookingReviewProps {
  step: "REVIEW" | "CONFIRMATION" | "HANDOFF";
  train: TrainResult | null;
  availability: Availability | null;
  passengers: Passenger[];
  selectedPassengerIds: string[];
  bookingContext: BookingContext | null;
  missingFields?: string[];
  onPrepareBooking: () => void;
  onConfirmHandoff: () => void;
  onBackToPassengers: () => void;
  onReset: () => void;
  isLoading?: boolean;
}

export const BookingReview: React.FC<BookingReviewProps> = ({
  step,
  train,
  availability,
  passengers,
  selectedPassengerIds,
  bookingContext,
  missingFields = [],
  onPrepareBooking,
  onConfirmHandoff,
  onBackToPassengers,
  onReset,
  isLoading = false,
}) => {
  const selectedPassengers = passengers.filter((p) =>
    selectedPassengerIds.includes(p.id)
  );

  const farePerPassenger = availability?.fare || bookingContext?.fare || 0;
  const totalFare = farePerPassenger * (selectedPassengers.length || 1);

  if (step === "HANDOFF") {
    return (
      <div className="handoff-card" role="region" aria-label="Booking Handoff Complete">
        <div className="handoff-header">
          <div className="success-icon" aria-hidden="true">
            🎉
          </div>
          <h2 className="handoff-title">Ready for Booking Handoff</h2>
          <p className="handoff-subtitle">
            Booking preparation complete in state:{" "}
            <strong>{formatState(bookingContext?.workflow_state || "BOOKING_HANDOFF")}</strong>
          </p>
        </div>

        <div className="summary-box">
          <div className="summary-row">
            <span className="summary-label">Booking Reference:</span>
            <span className="summary-value font-mono">
              {bookingContext?.booking_id || "N/A"}
            </span>
          </div>
          <div className="summary-row">
            <span className="summary-label">Train:</span>
            <span className="summary-value">
              {train?.train_number} - {train?.train_name}
            </span>
          </div>
          <div className="summary-row">
            <span className="summary-label">Route:</span>
            <span className="summary-value">
              {train?.source} ➔ {train?.destination}
            </span>
          </div>
          <div className="summary-row">
            <span className="summary-label">Journey Date:</span>
            <span className="summary-value">{formatDate(availability?.journey_date || "")}</span>
          </div>
          <div className="summary-row">
            <span className="summary-label">Passengers:</span>
            <span className="summary-value">{selectedPassengers.map((p) => p.name).join(", ")}</span>
          </div>
          <div className="summary-row">
            <span className="summary-label">Total Amount:</span>
            <span className="summary-value fare-value">{formatCurrency(totalFare)}</span>
          </div>
        </div>

        <div className="handoff-instruction-box">
          <h3 className="instruction-title">Next Steps (Human-in-the-Loop)</h3>
          <p className="instruction-text">
            In accordance with Railway Booking compliance rules, RailPilot has structured all
            passenger details, quota selections, and train timings. The final transaction will now
            be completed under your interactive control via the authorized browser session.
          </p>
        </div>

        <div className="card-actions">
          <button type="button" className="btn btn-primary btn-block" onClick={onReset}>
            Start Another Search
          </button>
        </div>
      </div>
    );
  }

  if (step === "CONFIRMATION") {
    return (
      <div className="confirmation-card" role="region" aria-label="Human Confirmation">
        <div className="card-header">
          <div>
            <h2 className="card-title">Confirm Booking Intent</h2>
            <p className="card-description">
              Please review all journey details before confirming handoff.
            </p>
          </div>
          <span className="state-badge badge-ready">READY FOR REVIEW</span>
        </div>

        <div className="review-grid">
          <div className="review-section">
            <h3 className="section-title">Train & Route</h3>
            <div className="detail-line">
              <strong>Train:</strong> {train?.train_number} - {train?.train_name}
            </div>
            <div className="detail-line">
              <strong>Route:</strong> {train?.source} ({train?.departure}) ➔ {train?.destination}{" "}
              ({train?.arrival})
            </div>
            <div className="detail-line">
              <strong>Date:</strong> {formatDate(availability?.journey_date || "")}
            </div>
            <div className="detail-line">
              <strong>Class & Quota:</strong> {availability?.travel_class} ({availability?.quota})
            </div>
          </div>

          <div className="review-section">
            <h3 className="section-title">Passengers ({selectedPassengers.length})</h3>
            <ul className="passengers-review-list">
              {selectedPassengers.map((p) => (
                <li key={p.id}>
                  {p.name} ({p.age}y, {p.gender})
                  {p.berth_preference ? ` • ${p.berth_preference}` : ""}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="fare-total-banner">
          <span>Total Fare:</span>
          <span className="fare-total-amount">{formatCurrency(totalFare)}</span>
        </div>

        <div className="card-actions-split">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onBackToPassengers}
            disabled={isLoading}
          >
            Modify Passengers
          </button>
          <button
            type="button"
            className="btn btn-success"
            onClick={onConfirmHandoff}
            disabled={isLoading}
          >
            {isLoading ? "Processing..." : "Confirm Booking Handoff ➔"}
          </button>
        </div>
      </div>
    );
  }

  // step === "REVIEW"
  return (
    <div className="review-card" role="region" aria-label="Booking Review">
      <div className="card-header">
        <div>
          <h2 className="card-title">Booking Summary</h2>
          <p className="card-description">
            Verify intent details and validate readiness with the MCP booking engine.
          </p>
        </div>
        <span className="state-badge badge-draft">
          {formatState(bookingContext?.workflow_state || "DRAFT")}
        </span>
      </div>

      {missingFields.length > 0 && (
        <div className="missing-fields-box" role="alert">
          <span className="missing-title">Incomplete Booking:</span>
          <span>Please complete the following details: {missingFields.join(", ")}</span>
        </div>
      )}

      <div className="review-table">
        <div className="review-row">
          <span className="review-label">Train</span>
          <span className="review-value">
            {train?.train_number} - {train?.train_name}
          </span>
        </div>
        <div className="review-row">
          <span className="review-label">Journey</span>
          <span className="review-value">
            {train?.source} ➔ {train?.destination} on {formatDate(availability?.journey_date || "")}
          </span>
        </div>
        <div className="review-row">
          <span className="review-label">Class & Quota</span>
          <span className="review-value">
            {availability?.travel_class} ({availability?.quota})
          </span>
        </div>
        <div className="review-row">
          <span className="review-label">Passengers</span>
          <span className="review-value">
            {selectedPassengers.map((p) => p.name).join(", ")}
          </span>
        </div>
        <div className="review-row">
          <span className="review-label">Total Estimated Fare</span>
          <span className="review-value fare-value">{formatCurrency(totalFare)}</span>
        </div>
      </div>

      <div className="card-actions-split">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onBackToPassengers}
          disabled={isLoading}
        >
          Back
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onPrepareBooking}
          disabled={isLoading}
        >
          {isLoading ? "Validating..." : "Prepare Booking (Validate) ➔"}
        </button>
      </div>
    </div>
  );
};
