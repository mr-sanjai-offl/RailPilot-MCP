import React from "react";
import { Availability, TrainResult } from "../mcp/types";
import { formatCurrency, formatDuration } from "../utils/formatters";

interface AvailabilityPanelProps {
  train: TrainResult;
  availability: Availability | null;
  selectedClass: string;
  selectedQuota: string;
  onUpdateClassQuota: (newClass: string, newQuota: string) => void;
  onProceedToPassengers: () => void;
  onChangeTrain: () => void;
  isLoading?: boolean;
}

const CLASSES = ["1A", "2A", "3A", "SL", "CC", "2S", "3E", "EC"];
const QUOTAS = [
  { value: "GENERAL", label: "General" },
  { value: "TATKAL", label: "Tatkal" },
  { value: "PREMIUM_TATKAL", label: "Premium Tatkal" },
  { value: "LADIES", label: "Ladies" },
  { value: "SENIOR_CITIZEN", label: "Senior Citizen" },
];

export const AvailabilityPanel: React.FC<AvailabilityPanelProps> = ({
  train,
  availability,
  selectedClass,
  selectedQuota,
  onUpdateClassQuota,
  onProceedToPassengers,
  onChangeTrain,
  isLoading = false,
}) => {
  const getStatusBadge = () => {
    if (!availability) {
      return <span className="status-badge badge-unknown">Checking...</span>;
    }
    switch (availability.status) {
      case "AVAILABLE":
        return (
          <span className="status-badge badge-available">
            AVAILABLE ({availability.available_count ?? 0})
          </span>
        );
      case "RAC":
        return (
          <span className="status-badge badge-rac">
            RAC ({availability.available_count ?? 0})
          </span>
        );
      case "WAITLIST":
        return <span className="status-badge badge-waitlist">WAITLIST</span>;
      case "NOT_AVAILABLE":
      default:
        return <span className="status-badge badge-unavailable">NOT AVAILABLE</span>;
    }
  };

  return (
    <div className="availability-card" role="region" aria-label="Seat Availability">
      <div className="card-header">
        <div className="header-details">
          <span className="train-number-badge">{train.train_number}</span>
          <h2 className="card-title">{train.train_name}</h2>
          <span className="route-summary">
            {train.source} ({train.departure}) ➔ {train.destination} ({train.arrival}) •{" "}
            {formatDuration(train.duration_minutes)}
          </span>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onChangeTrain}
          disabled={isLoading}
        >
          Change Train
        </button>
      </div>

      <div className="filter-controls-row">
        {/* Class Selection */}
        <div className="control-group">
          <label className="control-label">Class</label>
          <div className="pill-group" role="radiogroup" aria-label="Select Class">
            {CLASSES.map((cls) => (
              <button
                key={cls}
                type="button"
                className={`pill-btn ${selectedClass === cls ? "pill-active" : ""}`}
                onClick={() => onUpdateClassQuota(cls, selectedQuota)}
                disabled={isLoading}
                aria-pressed={selectedClass === cls}
              >
                {cls}
              </button>
            ))}
          </div>
        </div>

        {/* Quota Selection */}
        <div className="control-group">
          <label className="control-label">Quota</label>
          <div className="pill-group" role="radiogroup" aria-label="Select Quota">
            {QUOTAS.map((q) => (
              <button
                key={q.value}
                type="button"
                className={`pill-btn ${selectedQuota === q.value ? "pill-active" : ""}`}
                onClick={() => onUpdateClassQuota(selectedClass, q.value)}
                disabled={isLoading}
                aria-pressed={selectedQuota === q.value}
              >
                {q.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="availability-result-box">
        <div className="result-metric">
          <span className="metric-label">Status</span>
          <div className="metric-value">{getStatusBadge()}</div>
        </div>

        <div className="result-metric">
          <span className="metric-label">Fare (per passenger)</span>
          <span className="metric-value fare-value">
            {formatCurrency(availability?.fare)}
          </span>
        </div>
      </div>

      <div className="card-actions">
        <button
          type="button"
          className="btn btn-primary btn-block"
          onClick={onProceedToPassengers}
          disabled={isLoading || !availability}
        >
          {isLoading ? "Loading..." : "Continue to Passenger Selection ➔"}
        </button>
      </div>
    </div>
  );
};
