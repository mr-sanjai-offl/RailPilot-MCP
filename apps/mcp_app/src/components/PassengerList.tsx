import React from "react";
import { Passenger } from "../mcp/types";

interface PassengerListProps {
  passengers: Passenger[];
  selectedPassengerIds: string[];
  onTogglePassenger: (id: string) => void;
  onProceedToReview: () => void;
  onBackToAvailability: () => void;
  isLoading?: boolean;
}

export const PassengerList: React.FC<PassengerListProps> = ({
  passengers,
  selectedPassengerIds,
  onTogglePassenger,
  onProceedToReview,
  onBackToAvailability,
  isLoading = false,
}) => {
  const selectedCount = selectedPassengerIds.length;

  if (passengers.length === 0) {
    return (
      <div className="empty-state-card" role="status">
        <div className="empty-icon" aria-hidden="true">
          👥
        </div>
        <h3 className="empty-title">No saved passengers available</h3>
        <p className="empty-text">
          No passenger profiles were found in your RailPilot repository.
        </p>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onBackToAvailability}
        >
          Back to Availability
        </button>
      </div>
    );
  }

  return (
    <div className="passenger-selection-card">
      <div className="card-header">
        <div>
          <h2 className="card-title">Select Passengers</h2>
          <p className="card-description">
            Choose passengers from your saved profiles for this journey.
          </p>
        </div>
        <span className="counter-badge" aria-live="polite">
          {selectedCount} selected
        </span>
      </div>

      <div className="passengers-list" role="group" aria-label="Passenger selection list">
        {passengers.map((p) => {
          const isSelected = selectedPassengerIds.includes(p.id);
          return (
            <div
              key={p.id}
              className={`passenger-row ${isSelected ? "passenger-selected" : ""}`}
              onClick={() => onTogglePassenger(p.id)}
              role="checkbox"
              aria-checked={isSelected}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === " " || e.key === "Enter") {
                  e.preventDefault();
                  onTogglePassenger(p.id);
                }
              }}
            >
              <div className="passenger-checkbox" aria-hidden="true">
                <input
                  type="checkbox"
                  checked={isSelected}
                  onChange={() => {}} // handled by row container
                  tabIndex={-1}
                />
              </div>

              <div className="passenger-info">
                <h3 className="passenger-name">{p.name}</h3>
                <span className="passenger-meta">
                  Age: {p.age} • Gender: {p.gender}
                  {p.senior_citizen ? " • Senior Citizen" : ""}
                </span>
              </div>

              {p.berth_preference && (
                <span className="preference-badge">{p.berth_preference}</span>
              )}
            </div>
          );
        })}
      </div>

      <div className="card-actions-split">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onBackToAvailability}
          disabled={isLoading}
        >
          Back
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onProceedToReview}
          disabled={isLoading || selectedCount === 0}
        >
          {isLoading ? "Saving..." : `Continue to Review (${selectedCount}) ➔`}
        </button>
      </div>
    </div>
  );
};
