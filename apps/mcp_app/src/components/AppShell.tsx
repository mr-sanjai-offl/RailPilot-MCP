import React from "react";

interface AppShellProps {
  children: React.ReactNode;
  serviceStatus?: "ready" | "degraded" | "not_ready";
  onReset?: () => void;
  onOpenPreferences?: () => void;
  onToggleScheduler?: () => void;
  isSchedulerActive?: boolean;
  onToggleBrowserSession?: () => void;
  isBrowserSessionActive?: boolean;
}

export const AppShell: React.FC<AppShellProps> = ({
  children,
  serviceStatus = "ready",
  onReset,
  onOpenPreferences,
  onToggleScheduler,
  isSchedulerActive = false,
  onToggleBrowserSession,
  isBrowserSessionActive = false,
}) => {
  return (
    <div className="railpilot-shell">
      <header className="shell-header" role="banner">
        <div className="brand-group">
          <div className="brand-logo" aria-hidden="true">
            🚆
          </div>
          <div className="brand-text">
            <h1 className="brand-title">RailPilot MCP</h1>
            <p className="brand-subtitle">Conversational Railway Booking Assistant</p>
          </div>
        </div>

        <div className="header-actions">
          <div
            className={`status-pill status-${serviceStatus}`}
            title={`MCP Service is ${serviceStatus}`}
            role="status"
            aria-label={`Server status: ${serviceStatus}`}
          >
            <span className="status-dot" aria-hidden="true"></span>
            <span className="status-label">{serviceStatus.toUpperCase()}</span>
          </div>

          {onToggleScheduler && (
            <button
              type="button"
              className={`btn btn-sm ${isSchedulerActive ? "btn-primary" : "btn-secondary"}`}
              onClick={onToggleScheduler}
              aria-label="Toggle Tatkal scheduler"
            >
              ⏰ Tatkal Scheduler
            </button>
          )}

          {onToggleBrowserSession && (
            <button
              type="button"
              className={`btn btn-sm ${isBrowserSessionActive ? "btn-primary" : "btn-secondary"}`}
              onClick={onToggleBrowserSession}
              aria-label="Toggle browser handoff session"
            >
              🌐 Browser Handoff
            </button>
          )}

          {onOpenPreferences && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onOpenPreferences}
              aria-label="Open travel preferences"
            >
              Preferences
            </button>
          )}

          {onReset && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onReset}
              aria-label="Start a new booking session"
            >
              New Search
            </button>
          )}
        </div>
      </header>

      <main className="shell-main" role="main">
        {children}
      </main>

      <footer className="shell-footer" role="contentinfo">
        <p className="compliance-notice">
          <strong>Safety & Compliance Notice:</strong> RailPilot MCP adheres to human-in-the-loop
          standards. Final railway transactions and payments require user authorization and
          handoff. No automated CAPTCHA solving or autonomous payments are performed.
        </p>
      </footer>
    </div>
  );
};
