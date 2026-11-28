import React from "react";
import { getUserFriendlyErrorMessage } from "../utils/formatters";

interface StatusBannerProps {
  type?: "error" | "warning" | "info" | "success";
  code?: string;
  message?: string;
  onDismiss?: () => void;
}

export const StatusBanner: React.FC<StatusBannerProps> = ({
  type = "error",
  code,
  message,
  onDismiss,
}) => {
  if (!code && !message) return null;

  const friendlyText = getUserFriendlyErrorMessage(code, message);

  const getIcon = () => {
    switch (type) {
      case "error":
        return "⚠️";
      case "warning":
        return "⚡";
      case "success":
        return "✓";
      case "info":
      default:
        return "ℹ️";
    }
  };

  return (
    <div
      className={`status-banner banner-${type}`}
      role="alert"
      aria-live="assertive"
    >
      <div className="banner-icon" aria-hidden="true">
        {getIcon()}
      </div>
      <div className="banner-content">
        {code && <span className="banner-code">[{code}] </span>}
        <span className="banner-message">{friendlyText}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          className="banner-close"
          onClick={onDismiss}
          aria-label="Dismiss message"
        >
          ✕
        </button>
      )}
    </div>
  );
};
