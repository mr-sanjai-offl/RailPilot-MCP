import React, { useEffect, useState } from "react";
import { McpToolService } from "../mcp/tools";
import { BookingContext, ScheduledJob } from "../mcp/types";

interface TatkalSchedulerProps {
  toolService: McpToolService;
  userId: string;
  bookingContext?: BookingContext | null;
  onRefreshBooking?: () => void;
  onOpenBrowserSession?: (bookingId?: string, jobId?: string) => void;
}

export const TatkalScheduler: React.FC<TatkalSchedulerProps> = ({
  toolService,
  userId,
  bookingContext,
  onRefreshBooking,
  onOpenBrowserSession,
}) => {
  const [jobs, setJobs] = useState<ScheduledJob[]>([]);
  const [loading, setLoading] = useState(false);
  const [scheduling, setScheduling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [now, setNow] = useState<number>(Date.now());

  // 1. Fetch user's scheduled jobs
  const fetchJobs = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await toolService.getScheduledJobs(userId);
      if (res.status === "ok") {
        setJobs(res.data.jobs || []);
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load scheduled jobs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, [userId]);

  // 2. Pure local client-side countdown timer (1s interval) — zero LLM overhead
  useEffect(() => {
    const timer = setInterval(() => {
      setNow(Date.now());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const formatCountdown = (scheduledForIso: string) => {
    const target = new Date(scheduledForIso).getTime();
    const diffMs = target - now;
    if (diffMs <= 0) {
      return "00:00:00 (Window Open)";
    }
    const totalSecs = Math.floor(diffMs / 1000);
    const hours = Math.floor(totalSecs / 3600);
    const mins = Math.floor((totalSecs % 3600) / 60);
    const secs = totalSecs % 60;
    return `${hours.toString().padStart(2, "0")}:${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  const handleCancelJob = async (jobId: string) => {
    try {
      const res = await toolService.cancelScheduledJob(jobId, userId);
      if (res.status === "ok") {
        await fetchJobs();
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to cancel scheduled job");
    }
  };

  const handleScheduleCurrentBooking = async () => {
    if (!bookingContext?.booking_id) return;
    setScheduling(true);
    setError(null);
    try {
      const res = await toolService.scheduleTatkal(bookingContext.booking_id, userId);
      if (res.status === "ok") {
        await fetchJobs();
        if (onRefreshBooking) onRefreshBooking();
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to schedule Tatkal booking");
    } finally {
      setScheduling(false);
    }
  };

  const isTatkalQuota =
    bookingContext?.quota?.toUpperCase().includes("TATKAL") ||
    bookingContext?.quota?.toUpperCase() === "TQ" ||
    bookingContext?.quota?.toUpperCase() === "PT";

  return (
    <div className="tatkal-scheduler-card" role="region" aria-labelledby="tatkal-scheduler-title">
      <div className="scheduler-header">
        <div>
          <h2 id="tatkal-scheduler-title" className="scheduler-title">
            ⏰ Tatkal Automation Scheduler
          </h2>
          <p className="scheduler-subtitle">
            AC Tatkal opens at 10:00 AM IST • Non-AC Tatkal opens at 11:00 AM IST. Prepares booking at exact opening instant for human authorization.
          </p>
        </div>
        <button
          type="button"
          onClick={fetchJobs}
          className="btn btn-secondary btn-sm"
          disabled={loading}
          aria-label="Refresh scheduled jobs"
        >
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {/* Schedule current active booking if applicable */}
      {bookingContext?.booking_id && isTatkalQuota && (
        <div className="schedule-action-box">
          <div>
            <strong>Active Booking:</strong> {bookingContext.source} → {bookingContext.destination} ({bookingContext.train_number || "Train Selected"})
            <div className="text-muted">Quota: {bookingContext.quota} • Class: {bookingContext.travel_class}</div>
          </div>
          <button
            type="button"
            onClick={handleScheduleCurrentBooking}
            className="btn btn-primary btn-sm"
            disabled={scheduling}
          >
            {scheduling ? "Scheduling..." : "Schedule for Tatkal Opening"}
          </button>
        </div>
      )}

      {/* Jobs list */}
      {jobs.length === 0 ? (
        <div className="empty-scheduler-state">
          <p>No active Tatkal jobs scheduled. When booking with Tatkal quota, schedule here to wake at exact opening.</p>
        </div>
      ) : (
        <div className="job-list" role="list">
          {jobs.map((job) => {
            const canCancel = job.status === "SCHEDULED" || job.status === "USER_ACTION_REQUIRED";

            return (
              <div key={job.job_id} className={`job-item status-${job.status.toLowerCase()}`} role="listitem">
                <div className="job-info">
                  <div className="job-route-row">
                    <span className="job-route">{job.route_summary || "Route"}</span>
                    <span className={`status-badge badge-${job.status.toLowerCase()}`}>
                      {job.status}
                    </span>
                  </div>

                  <div className="job-meta-row">
                    <span><strong>Class:</strong> {job.class}</span>
                    <span><strong>Quota:</strong> {job.quota}</span>
                    <span><strong>Opens:</strong> {new Date(job.scheduled_for).toLocaleString()}</span>
                  </div>

                  {job.status === "SCHEDULED" && (
                    <div className="countdown-box" aria-live="polite">
                      <span className="countdown-label">Opening in:</span>
                      <span className="countdown-timer">{formatCountdown(job.scheduled_for)}</span>
                    </div>
                  )}

                  {job.status === "USER_ACTION_REQUIRED" && (
                    <div className="user-action-alert" role="status">
                      🔔 <strong>Tatkal Window Open:</strong> Booking is prepared! Human authorization required to proceed with railway handoff.
                    </div>
                  )}

                  {job.error_message && (
                    <div className="job-error-text">Reason: {job.error_message}</div>
                  )}
                </div>

                <div className="job-actions">
                  {job.status === "USER_ACTION_REQUIRED" && onOpenBrowserSession && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => onOpenBrowserSession(job.booking_id ?? undefined, job.job_id)}
                      aria-label={`Open browser handoff for ${job.route_summary || job.job_id}`}
                    >
                      🌐 Open Handoff
                    </button>
                  )}
                  {canCancel && (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleCancelJob(job.job_id)}
                      aria-label={`Cancel schedule for ${job.route_summary || job.job_id}`}
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
