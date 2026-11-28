import React from "react";
import { FlowStep } from "../state/booking";
import { BookingWorkflowState } from "../mcp/types";
import { formatState } from "../utils/formatters";

interface BookingProgressProps {
  currentStep: FlowStep;
  workflowState?: BookingWorkflowState;
  onStepClick?: (step: FlowStep) => void;
}

const STEPS: { key: FlowStep; label: string }[] = [
  { key: "SEARCH", label: "Search" },
  { key: "TRAINS", label: "Trains" },
  { key: "AVAILABILITY", label: "Availability" },
  { key: "PASSENGERS", label: "Passengers" },
  { key: "REVIEW", label: "Review" },
  { key: "CONFIRMATION", label: "Confirm" },
  { key: "HANDOFF", label: "Handoff" },
];

export const BookingProgress: React.FC<BookingProgressProps> = ({
  currentStep,
  workflowState,
}) => {
  const currentIndex = STEPS.findIndex((s) => s.key === currentStep);

  return (
    <nav className="booking-progress-container" aria-label="Booking Progress">
      <div className="progress-steps" role="list">
        {STEPS.map((step, idx) => {
          const isCompleted = idx < currentIndex;
          const isCurrent = idx === currentIndex;

          let stepClass = "progress-step";
          if (isCurrent) stepClass += " step-current";
          if (isCompleted) stepClass += " step-completed";

          return (
            <div
              key={step.key}
              className={stepClass}
              role="listitem"
              aria-current={isCurrent ? "step" : undefined}
            >
              <div className="step-circle" aria-hidden="true">
                {isCompleted ? "✓" : idx + 1}
              </div>
              <span className="step-label">{step.label}</span>
            </div>
          );
        })}
      </div>

      {workflowState && (
        <div className="backend-state-tag" title="Authoritative State from MCP Booking Engine">
          <span className="state-tag-label">Engine State:</span>
          <span className="state-tag-value">{formatState(workflowState)}</span>
        </div>
      )}
    </nav>
  );
};
