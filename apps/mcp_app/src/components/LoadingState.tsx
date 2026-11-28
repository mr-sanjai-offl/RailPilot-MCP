import React from "react";

interface LoadingStateProps {
  action?: string | null;
  message?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({ action, message }) => {
  const getActionMessage = (act?: string | null) => {
    switch (act) {
      case "searching":
        return "Searching Indian Railways train schedules...";
      case "availability":
        return "Checking real-time seat availability...";
      case "passengers":
        return "Loading registered passenger profiles...";
      case "selecting_train":
        return "Locking train selection in state machine...";
      case "selecting_passengers":
        return "Associating passengers with booking context...";
      case "preparing":
        return "Validating booking readiness with MCP service...";
      case "handoff":
        return "Preparing human-in-the-loop booking handoff...";
      default:
        return "Communicating with RailPilot MCP Server...";
    }
  };

  const displayText = message || getActionMessage(action);

  return (
    <div className="loading-state-box" role="status" aria-live="polite">
      <div className="spinner" aria-hidden="true"></div>
      <p className="loading-text">{displayText}</p>
    </div>
  );
};
