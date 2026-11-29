/**
 * RailPilot MCP Domain and Protocol Types.
 * Matches backend schemas from src/railpilot/schemas/
 */

export type TravelClass = "1A" | "2A" | "3A" | "SL" | "CC" | "2S" | "3E" | "EC";

export type Quota = "GENERAL" | "TATKAL" | "PREMIUM_TATKAL" | "LADIES" | "SENIOR_CITIZEN";

export type AvailabilityStatus = "AVAILABLE" | "RAC" | "WAITLIST" | "NOT_AVAILABLE" | "UNKNOWN";

export type BookingWorkflowState =
  | "IDLE"
  | "COLLECTING_DETAILS"
  | "DETAILS_COMPLETE"
  | "SEARCHING"
  | "TRAIN_SELECTED"
  | "PASSENGERS_READY"
  | "REVIEW"
  | "USER_CONFIRMED"
  | "BOOKING_HANDOFF"
  | "COMPLETED"
  | "FAILED"
  | "CANCELLED";

export interface TrainResult {
  train_number: string;
  train_name: string;
  source: string;
  destination: string;
  departure: string;
  arrival: string;
  duration_minutes: number;
}

export interface Availability {
  train_number: string;
  journey_date: string;
  travel_class: string;
  quota: string;
  status: AvailabilityStatus;
  available_count: number | null;
  fare: number | null;
}

export interface Passenger {
  id: string;
  name: string;
  age: number;
  gender: string;
  berth_preference?: string | null;
  senior_citizen?: boolean;
}

export interface BookingContext {
  booking_id: string;
  workflow_state: BookingWorkflowState;
  journey_date: string;
  source: string;
  destination: string;
  travel_class?: string | null;
  quota?: string | null;
  train_number?: string | null;
  train_name?: string | null;
  fare?: number | null;
  passenger_ids?: string[] | null;
  passenger_count?: number;
}

export interface SystemStatus {
  service: string;
  version: string;
  environment: string;
  status: "ready" | "degraded" | "not_ready";
}

export interface UserMemory {
  id: string;
  key: string;
  value: string;
  memory_type: string;
  importance: string;
}

// MCP Response Envelopes
export interface McpSuccessResponse<T> {
  status: "ok";
  data: T;
}

export interface McpIncompleteResponse {
  status: "incomplete";
  missing: string[];
}

export interface McpErrorDetails {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface McpErrorResponse {
  status: "error";
  error: McpErrorDetails;
}

export type McpResponse<T> = McpSuccessResponse<T> | McpIncompleteResponse | McpErrorResponse;

// Tool Parameter Interfaces
export interface SearchTrainsArgs {
  source: string;
  destination: string;
  journey_date: string;
  travel_class?: string;
  quota?: string;
}

export interface GetAvailabilityArgs {
  train_number: string;
  journey_date: string;
  travel_class?: string;
  quota?: string;
}

export interface GetPassengersArgs {
  user_id: string;
}

export interface GetBookingContextArgs {
  booking_id: string;
  user_id: string;
}

export interface SelectTrainArgs {
  booking_id: string;
  user_id: string;
  train_number: string;
  travel_class?: string;
  quota?: string;
}

export interface SelectPassengersArgs {
  booking_id: string;
  user_id: string;
  passenger_ids: string[];
}

export interface PrepareBookingArgs {
  booking_id: string;
  user_id: string;
}

export interface SaveBookingArgs {
  user_id: string;
  source: string;
  destination: string;
  journey_date: string;
  travel_class?: string;
  quota?: string;
}

export interface RememberPreferenceArgs {
  user_id: string;
  key: string;
  value: string;
  memory_type?: string;
  importance?: string;
}

export interface ForgetMemoryArgs {
  user_id: string;
  memory_id?: string;
  key?: string;
}

// Phase 05 Tatkal Scheduler Types
export type JobStatusType =
  | "SCHEDULED"
  | "PREPARING"
  | "READY_FOR_HANDOFF"
  | "USER_ACTION_REQUIRED"
  | "COMPLETED"
  | "CANCELLED"
  | "FAILED"
  | "EXPIRED";

export interface ScheduledJob {
  job_id: string;
  booking_id?: string | null;
  status: JobStatusType;
  scheduled_for: string;
  class?: string | null;
  quota?: string | null;
  route_summary?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  error_code?: string | null;
  error_message?: string | null;
}

export interface ScheduleTatkalArgs {
  booking_id: string;
  user_id?: string;
}

export interface CancelScheduledJobArgs {
  job_id: string;
  user_id: string;
}

// Phase 06 Browser Session Handoff Types
export type BrowserSessionStatusType =
  | "CREATED"
  | "READY"
  | "USER_OPENED"
  | "USER_ACTION_REQUIRED"
  | "COMPLETED"
  | "CLOSED"
  | "EXPIRED"
  | "FAILED";

export type BrowserHandoffResultType =
  | "BOOKING_SUBMITTED"
  | "BOOKING_NOT_COMPLETED"
  | "USER_CANCELLED"
  | "UNKNOWN";

export interface BrowserHandoffPackage {
  type: string;
  token: string;
  expires_at: string;
}

export interface BrowserSession {
  session_id: string;
  booking_id: string;
  scheduled_job_id?: string | null;
  status: BrowserSessionStatusType;
  provider?: string;
  expires_at: string;
  created_at?: string;
  handoff?: BrowserHandoffPackage | null;
  required_action?: string | null;
}

export interface CreateBrowserHandoffArgs {
  booking_id: string;
  user_id?: string;
  scheduled_job_id?: string;
}

export interface GetBrowserSessionArgs {
  session_id: string;
  user_id: string;
}

export interface ListBrowserSessionsArgs {
  user_id: string;
  status?: string;
  booking_id?: string;
  limit?: number;
}

export interface CloseBrowserSessionArgs {
  session_id: string;
  user_id: string;
}

export interface CompleteBrowserHandoffArgs {
  session_id: string;
  user_id: string;
  result?: BrowserHandoffResultType;
}
