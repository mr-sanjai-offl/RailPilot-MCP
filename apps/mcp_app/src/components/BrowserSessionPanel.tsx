import React, { useEffect, useState } from "react";
import { McpToolService } from "../mcp/tools";
import { BookingContext, BrowserSession, ScheduledJob } from "../mcp/types";

interface BrowserSessionPanelProps {
  toolService: McpToolService;
  userId: string;
  bookingContext?: BookingContext | null;
  scheduledJob?: ScheduledJob | null;
  onClose?: () => void;
  onRefreshBooking?: () => void;
}

export const BrowserSessionPanel: React.FC<BrowserSessionPanelProps> = ({
  toolService,
  userId,
  bookingContext,
  scheduledJob,
  onClose,
  onRefreshBooking,
}) => {
  const [session, setSession] = useState<BrowserSession | null>(null);
  const [sessions, setSessions] = useState<BrowserSession[]>([]);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [now, setNow] = useState<number>(Date.now());

  // 1. Fetch user's browser sessions
  const fetchSessions = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await toolService.listBrowserSessions({
        user_id: userId,
        booking_id: bookingContext?.booking_id,
      });
      if (res.status === "ok") {
        const fetched = res.data.sessions || [];
        setSessions(fetched);
        // Set the most recent active or latest session
        if (fetched.length > 0) {
          const active = fetched.find((s) => s.status !== "CLOSED" && s.status !== "EXPIRED");
          setSession(active || fetched[0]);
        }
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load browser sessions");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, [userId, bookingContext?.booking_id]);

  // 2. Pure local client-side countdown timer (1s interval) — zero LLM overhead
  useEffect(() => {
    const timer = setInterval(() => {
      setNow(Date.now());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const formatCountdown = (expiresAtIso: string) => {
    const target = new Date(expiresAtIso).getTime();
    const diffMs = target - now;
    if (diffMs <= 0) {
      return "00:00 (Expired)";
    }
    const totalSecs = Math.floor(diffMs / 1000);
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  // 3. Create browser handoff session
  const handleCreateHandoff = async () => {
    if (!bookingContext?.booking_id) {
      setError("No active booking to create a handoff for.");
      return;
    }
    setActionLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await toolService.createBrowserHandoff({
        booking_id: bookingContext.booking_id,
        user_id: userId,
        scheduled_job_id: scheduledJob?.job_id,
      });
      if (res.status === "ok") {
        setSession(res.data);
        setSuccessMsg("Browser handoff session ready. Open session to continue on railway website.");
        fetchSessions();
        if (onRefreshBooking) onRefreshBooking();
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create browser handoff");
    } finally {
      setActionLoading(false);
    }
  };

  // 4. Refresh current session status
  const handleRefreshStatus = async () => {
    if (!session?.session_id) return;
    setActionLoading(true);
    setError(null);
    try {
      const res = await toolService.getBrowserSession({
        session_id: session.session_id,
        user_id: userId,
      });
      if (res.status === "ok") {
        setSession(res.data);
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to refresh session status");
    } finally {
      setActionLoading(false);
    }
  };

  // 5. Close session
  const handleCloseSession = async () => {
    if (!session?.session_id) return;
    setActionLoading(true);
    setError(null);
    try {
      const res = await toolService.closeBrowserSession({
        session_id: session.session_id,
        user_id: userId,
      });
      if (res.status === "ok") {
        setSuccessMsg("Browser handoff session closed.");
        fetchSessions();
        if (onRefreshBooking) onRefreshBooking();
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to close browser session");
    } finally {
      setActionLoading(false);
    }
  };

  // 6. Complete handoff (user confirms booking completed)
  const handleCompleteHandoff = async (result: "BOOKING_SUBMITTED" | "USER_CANCELLED") => {
    if (!session?.session_id) return;
    setActionLoading(true);
    setError(null);
    try {
      const res = await toolService.completeBrowserHandoff({
        session_id: session.session_id,
        user_id: userId,
        result,
      });
      if (res.status === "ok") {
        setSuccessMsg(
          result === "BOOKING_SUBMITTED"
            ? "Booking completed! Handoff finalized."
            : "Handoff marked as cancelled."
        );
        fetchSessions();
        if (onRefreshBooking) onRefreshBooking();
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to complete browser handoff");
    } finally {
      setActionLoading(false);
    }
  };

  const getStatusBadgeClass = (status: string) => {
    switch (status) {
      case "READY":
        return "badge-success";
      case "USER_OPENED":
      case "USER_ACTION_REQUIRED":
        return "badge-warning";
      case "COMPLETED":
        return "badge-primary";
      case "EXPIRED":
      case "FAILED":
      case "CLOSED":
        return "badge-danger";
      default:
        return "badge-secondary";
    }
  };

  const isSessionActive = session && session.status !== "CLOSED" && session.status !== "EXPIRED" && session.status !== "COMPLETED";

  return (
    <div className="browser-session-card">
      <div className="browser-session-header">
        <div className="browser-session-title-group">
          <span className="browser-session-icon">🌐</span>
          <div>
            <h3 className="browser-session-title">Browser Session Handoff</h3>
            <p className="browser-session-subtitle">
              Human-in-the-Loop Railway Booking Execution
            </p>
          </div>
        </div>
        {onClose && (
          <button className="btn-icon" onClick={onClose} aria-label="Close panel">
            ✕
          </button>
        )}
      </div>

      {/* Mandatory Human-in-the-Loop Security Notice */}
      <div className="human-action-banner" role="alert">
        <div className="human-action-title">
          <span className="warning-symbol">⚠️</span> Human Action Required
        </div>
        <p className="human-action-desc">
          RailPilot prepares your booking details, but never performs railway login, CAPTCHA solving, payment, or final submission. You must complete:
        </p>
        <ul className="human-action-checklist">
          <li>✓ Railway account authentication</li>
          <li>✓ CAPTCHA verification (if presented)</li>
          <li>✓ Passenger & journey review</li>
          <li>✓ Payment transaction</li>
          <li>✓ Final booking submission</li>
        </ul>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {successMsg && <div className="alert alert-success">{successMsg}</div>}

      {/* Tatkal Specific Alert */}
      {scheduledJob && scheduledJob.status === "USER_ACTION_REQUIRED" && (
        <div className="tatkal-handoff-alert" role="status">
          <strong>Tatkal Booking Window Open!</strong> Train {scheduledJob.route_summary || "Selected"} is ready for handoff.
        </div>
      )}

      {/* Main Content: Active Session or Create Handoff */}
      {session && isSessionActive ? (
        <div className="active-session-details">
          <div className="session-status-row">
            <div>
              <span className="text-muted">Status: </span>
              <span className={`badge ${getStatusBadgeClass(session.status)}`}>
                {session.status}
              </span>
            </div>
            <div className="session-countdown">
              <span className="text-muted">Expires in: </span>
              <strong className="countdown-timer">{formatCountdown(session.expires_at)}</strong>
            </div>
          </div>

          <div className="session-info-grid">
            <div className="info-item">
              <span className="info-label">Session ID</span>
              <span className="info-value font-mono">{session.session_id.slice(0, 8)}...</span>
            </div>
            <div className="info-item">
              <span className="info-label">Booking ID</span>
              <span className="info-value font-mono">{session.booking_id.slice(0, 8)}...</span>
            </div>
            {session.handoff && (
              <div className="info-item full-width">
                <span className="info-label">One-Time Handoff Token</span>
                <span className="info-value font-mono token-highlight">{session.handoff.token.slice(0, 16)}...</span>
              </div>
            )}
          </div>

          {/* Prepared Details Summary */}
          {bookingContext && (
            <div className="prepared-details-summary">
              <span className="section-subtitle">Prepared by RailPilot:</span>
              <div className="summary-pills">
                <span className="summary-pill">Route: {bookingContext.source} → {bookingContext.destination}</span>
                <span className="summary-pill">Train: {bookingContext.train_number || "12674"}</span>
                <span className="summary-pill">Date: {bookingContext.journey_date}</span>
                <span className="summary-pill">Class: {bookingContext.travel_class}</span>
                <span className="summary-pill">Quota: {bookingContext.quota}</span>
              </div>
            </div>
          )}

          {/* Session Action Controls */}
          <div className="session-actions">
            <button
              className="btn btn-primary"
              onClick={() => {
                window.open("https://www.irctc.co.in", "_blank");
              }}
              aria-label="Open railway website"
            >
              Open Railway Session ↗
            </button>
            <button
              className="btn btn-secondary"
              onClick={handleRefreshStatus}
              disabled={loading || actionLoading}
            >
              {loading ? "Refreshing..." : "Refresh Status"}
            </button>
            <button
              className="btn btn-danger"
              onClick={handleCloseSession}
              disabled={actionLoading}
            >
              Close Session
            </button>
          </div>

          {/* User Confirmation Step */}
          <div className="completion-controls">
            <span className="completion-prompt">After completing your booking in browser:</span>
            <div className="completion-buttons">
              <button
                className="btn btn-outline-success"
                onClick={() => handleCompleteHandoff("BOOKING_SUBMITTED")}
                disabled={actionLoading}
              >
                ✓ Mark Booking Completed
              </button>
              <button
                className="btn btn-outline-secondary"
                onClick={() => handleCompleteHandoff("USER_CANCELLED")}
                disabled={actionLoading}
              >
                ✕ Cancelled on Railway Website
              </button>
            </div>
          </div>
        </div>
      ) : (
        /* No active session: show create trigger */
        <div className="no-active-session">
          {bookingContext ? (
            <div className="booking-ready-summary">
              <p className="summary-instruction">
                Your booking details have been prepared and reviewed. Create a browser handoff session to securely proceed with human-controlled booking.
              </p>
              <div className="summary-pills">
                <span className="summary-pill">Route: {bookingContext.source} → {bookingContext.destination}</span>
                <span className="summary-pill">Train: {bookingContext.train_number || "Selected"}</span>
                <span className="summary-pill">Date: {bookingContext.journey_date}</span>
                <span className="summary-pill">Class: {bookingContext.travel_class} ({bookingContext.quota})</span>
                <span className="summary-pill">Passengers: {bookingContext.passenger_ids?.length || 0}</span>
              </div>
              <button
                className="btn btn-primary btn-block"
                onClick={handleCreateHandoff}
                disabled={actionLoading}
              >
                {actionLoading ? "Creating Handoff..." : "Create Browser Handoff Session"}
              </button>
            </div>
          ) : (
            <div className="no-booking-notice">
              <p className="text-muted">No active booking selected. Search and review a train to create a browser handoff.</p>
            </div>
          )}
        </div>
      )}

      {/* Historical Sessions List */}
      {sessions.length > 0 && (
        <div className="historical-sessions-section">
          <h4 className="historical-title">Recent Handoff Sessions</h4>
          <div className="sessions-list">
            {sessions.slice(0, 3).map((s) => (
              <div key={s.session_id} className="session-history-item">
                <span className={`badge badge-sm ${getStatusBadgeClass(s.status)}`}>{s.status}</span>
                <span className="session-id-snippet font-mono">{s.session_id.slice(0, 8)}</span>
                <span className="text-muted text-xs">
                  {new Date(s.expires_at) < new Date(now) ? "Expired" : "Active"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
