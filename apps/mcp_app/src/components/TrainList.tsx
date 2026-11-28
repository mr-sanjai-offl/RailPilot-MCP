import React from "react";
import { TrainResult } from "../mcp/types";
import { TrainCard } from "./TrainCard";

interface TrainListProps {
  trains: TrainResult[];
  onSelectTrain: (train: TrainResult) => void;
  selectedTrainNumber?: string | null;
  onBackToSearch: () => void;
  isLoading?: boolean;
}

export const TrainList: React.FC<TrainListProps> = ({
  trains,
  onSelectTrain,
  selectedTrainNumber,
  onBackToSearch,
  isLoading = false,
}) => {
  if (trains.length === 0) {
    return (
      <div className="empty-state-card" role="status">
        <div className="empty-icon" aria-hidden="true">
          🔍
        </div>
        <h3 className="empty-title">No trains found</h3>
        <p className="empty-text">
          No trains found for this route and date. Try modifying your stations or picking an alternative date.
        </p>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onBackToSearch}
        >
          Back to Search
        </button>
      </div>
    );
  }

  return (
    <div className="train-list-section">
      <div className="section-header">
        <div>
          <h2 className="section-title">Available Trains ({trains.length})</h2>
          <p className="section-subtitle">
            Showing matching schedules. Select a train to inspect seat availability and fares.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onBackToSearch}
          disabled={isLoading}
        >
          Modify Search
        </button>
      </div>

      <div className="trains-grid" role="list">
        {trains.map((train) => (
          <TrainCard
            key={train.train_number}
            train={train}
            onSelect={onSelectTrain}
            isSelected={selectedTrainNumber === train.train_number}
            disabled={isLoading}
          />
        ))}
      </div>
    </div>
  );
};
