import React from "react";
import { TrainResult } from "../mcp/types";
import { formatDuration } from "../utils/formatters";

interface TrainCardProps {
  train: TrainResult;
  onSelect: (train: TrainResult) => void;
  isSelected?: boolean;
  disabled?: boolean;
}

export const TrainCard: React.FC<TrainCardProps> = ({
  train,
  onSelect,
  isSelected = false,
  disabled = false,
}) => {
  return (
    <div
      className={`train-card ${isSelected ? "card-selected" : ""}`}
      tabIndex={0}
      role="article"
      aria-label={`Train ${train.train_number} ${train.train_name}`}
    >
      <div className="train-header">
        <div className="train-identity">
          <span className="train-number-badge">{train.train_number}</span>
          <h3 className="train-name">{train.train_name}</h3>
        </div>
        <span className="duration-tag">{formatDuration(train.duration_minutes)}</span>
      </div>

      <div className="train-schedule">
        <div className="schedule-point">
          <span className="schedule-time">{train.departure}</span>
          <span className="station-code">{train.source}</span>
        </div>

        <div className="schedule-track" aria-hidden="true">
          <div className="track-line"></div>
          <span className="track-icon">➔</span>
        </div>

        <div className="schedule-point">
          <span className="schedule-time">{train.arrival}</span>
          <span className="station-code">{train.destination}</span>
        </div>
      </div>

      <div className="card-footer-action">
        <button
          type="button"
          className={`btn ${isSelected ? "btn-secondary" : "btn-primary"} btn-sm`}
          onClick={() => onSelect(train)}
          disabled={disabled}
          aria-label={`Select train ${train.train_number} ${train.train_name}`}
        >
          {isSelected ? "Selected ✓" : "Select Train"}
        </button>
      </div>
    </div>
  );
};
