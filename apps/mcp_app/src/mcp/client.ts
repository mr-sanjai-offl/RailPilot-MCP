/**
 * Lightweight MCP Client bridge.
 * Interacts with MCP Host via standard postMessage JSON-RPC (SEP-1865)
 * and provides mock fallback for standalone browser preview & local testing.
 */

import {
  Availability,
  BookingContext,
  BrowserSession,
  GetAvailabilityArgs,
  McpResponse,
  Passenger,
  SaveBookingArgs,
  ScheduledJob,
  SearchTrainsArgs,
  SelectPassengersArgs,
  SelectTrainArgs,
  SystemStatus,
  TrainResult,
  UserMemory,
} from "./types";

export interface IMcpClient {
  callTool<T>(name: string, args: Record<string, unknown>): Promise<McpResponse<T>>;
}

/**
 * Deterministic Mock Client for standalone development and Vitest tests.
 * Mirrors MockRailwayProvider and BookingService data.
 */
export class MockMcpClient implements IMcpClient {
  private currentBooking: BookingContext = {
    booking_id: "mock-booking-001",
    workflow_state: "IDLE",
    journey_date: new Date(Date.now() + 86400000).toISOString().split("T")[0],
    source: "ED",
    destination: "MAS",
    travel_class: "3A",
    quota: "GENERAL",
    train_number: null,
    train_name: null,
    fare: null,
    passenger_ids: [],
    passenger_count: 0,
  };

  private passengers: Passenger[] = [
    {
      id: "pass-001",
      name: "Ravi Kumar",
      age: 34,
      gender: "M",
      berth_preference: "LOWER",
      senior_citizen: false,
    },
    {
      id: "pass-002",
      name: "Ananya Sharma",
      age: 29,
      gender: "F",
      berth_preference: "SIDE_LOWER",
      senior_citizen: false,
    },
    {
      id: "pass-003",
      name: "Lakshmi Narayanan",
      age: 63,
      gender: "F",
      berth_preference: "LOWER",
      senior_citizen: true,
    },
  ];

  private scheduledJobs: ScheduledJob[] = [];
  private browserSessions: BrowserSession[] = [];

  private memories: UserMemory[] = [
    {
      id: "mem-001",
      key: "preferred_source",
      value: "Erode",
      memory_type: "TRAVEL_PREFERENCE",
      importance: "HIGH",
    },
    {
      id: "mem-002",
      key: "preferred_destination",
      value: "Chennai",
      memory_type: "TRAVEL_PREFERENCE",
      importance: "HIGH",
    },
    {
      id: "mem-003",
      key: "preferred_class",
      value: "3A",
      memory_type: "CLASS_PREFERENCE",
      importance: "MEDIUM",
    },
  ];

  async callTool<T>(name: string, args: Record<string, unknown>): Promise<McpResponse<T>> {
    // Artificial small delay for UI realism
    await new Promise((r) => setTimeout(r, 150));

    switch (name) {
      case "railpilot_status": {
        const status: SystemStatus = {
          service: "railpilot",
          version: "0.1.0",
          environment: "development",
          status: "ready",
        };
        return { status: "ok", data: status as unknown as T };
      }

      case "search_trains": {
        const { source, destination } = args as unknown as SearchTrainsArgs;
        const normSrc = (source || "").toUpperCase();
        const normDst = (destination || "").toUpperCase();

        if (normSrc.includes("UNKNOWN") || normDst.includes("UNKNOWN")) {
          return {
            status: "error",
            error: {
              code: "STATION_NOT_FOUND",
              message: `Station '${source}' or '${destination}' not found. Try Erode (ED) or Chennai (MAS).`,
            },
          };
        }

        const trains: TrainResult[] = [
          {
            train_number: "12674",
            train_name: "Cheran Superfast Express",
            source: "ED",
            destination: "MAS",
            departure: "22:50",
            arrival: "07:00",
            duration_minutes: 490,
          },
          {
            train_number: "12676",
            train_name: "Kovai Superfast Express",
            source: "ED",
            destination: "MAS",
            departure: "16:05",
            arrival: "22:50",
            duration_minutes: 405,
          },
          {
            train_number: "22638",
            train_name: "West Coast Superfast Express",
            source: "ED",
            destination: "MAS",
            departure: "02:15",
            arrival: "10:15",
            duration_minutes: 480,
          },
        ];
        return { status: "ok", data: { trains } as unknown as T };
      }

      case "get_availability": {
        const { train_number, journey_date, travel_class, quota } =
          args as unknown as GetAvailabilityArgs;
        if (train_number === "99999") {
          return {
            status: "error",
            error: {
              code: "TRAIN_NOT_FOUND",
              message: `Train ${train_number} not found.`,
            },
          };
        }

        const avail: Availability = {
          train_number,
          journey_date,
          travel_class: travel_class || "3A",
          quota: quota || "GENERAL",
          status: "AVAILABLE",
          available_count: 42,
          fare: 850.0,
        };
        return { status: "ok", data: { availability: avail } as unknown as T };
      }

      case "get_passengers": {
        return { status: "ok", data: { passengers: this.passengers } as unknown as T };
      }

      case "get_booking_context": {
        return { status: "ok", data: { ...this.currentBooking } as unknown as T };
      }

      case "select_train": {
        const { train_number, travel_class, quota } = args as unknown as SelectTrainArgs;
        this.currentBooking.train_number = train_number;
        this.currentBooking.train_name =
          train_number === "12674"
            ? "Cheran Superfast Express"
            : train_number === "12676"
              ? "Kovai Superfast Express"
              : "West Coast Superfast Express";
        this.currentBooking.travel_class = travel_class || "3A";
        this.currentBooking.quota = quota || "GENERAL";
        this.currentBooking.fare = 850.0;
        this.currentBooking.workflow_state = "TRAIN_SELECTED";

        return {
          status: "ok",
          data: {
            booking_id: this.currentBooking.booking_id,
            workflow_state: this.currentBooking.workflow_state,
            train_number,
            train_name: this.currentBooking.train_name,
            travel_class: this.currentBooking.travel_class,
            quota: this.currentBooking.quota,
            fare: this.currentBooking.fare,
          } as unknown as T,
        };
      }

      case "select_passengers": {
        const { passenger_ids } = args as unknown as SelectPassengersArgs;
        this.currentBooking.passenger_ids = passenger_ids;
        this.currentBooking.passenger_count = passenger_ids.length;
        this.currentBooking.workflow_state = "PASSENGERS_READY";

        return {
          status: "ok",
          data: {
            booking_id: this.currentBooking.booking_id,
            workflow_state: this.currentBooking.workflow_state,
            passenger_count: passenger_ids.length,
            passenger_ids,
          } as unknown as T,
        };
      }

      case "prepare_booking": {
        const missing: string[] = [];
        if (!this.currentBooking.train_number) missing.push("train_number");
        if (
          !this.currentBooking.passenger_ids ||
          this.currentBooking.passenger_ids.length === 0
        ) {
          missing.push("passenger_ids");
        }

        if (missing.length > 0) {
          return {
            status: "incomplete",
            missing,
          };
        }

        this.currentBooking.workflow_state = "REVIEW";
        return {
          status: "ok",
          data: {
            booking_id: this.currentBooking.booking_id,
            workflow_state: this.currentBooking.workflow_state,
            summary: {
              route: `${this.currentBooking.source} -> ${this.currentBooking.destination}`,
              date: this.currentBooking.journey_date,
              train: `${this.currentBooking.train_number} - ${this.currentBooking.train_name}`,
              class_quota: `${this.currentBooking.travel_class} (${this.currentBooking.quota})`,
              passengers: this.currentBooking.passenger_ids?.length || 0,
              total_fare: (this.currentBooking.fare || 850) * (this.currentBooking.passenger_ids?.length || 1),
            },
          } as unknown as T,
        };
      }

      case "save_booking": {
        const { source, destination, journey_date, travel_class, quota } =
          args as unknown as SaveBookingArgs;
        this.currentBooking = {
          booking_id: `booking-${Date.now().toString(36)}`,
          workflow_state: "IDLE",
          source,
          destination,
          journey_date,
          travel_class: travel_class || "3A",
          quota: quota || "GENERAL",
          train_number: null,
          train_name: null,
          fare: null,
          passenger_ids: [],
          passenger_count: 0,
        };

        return {
          status: "ok",
          data: {
            booking_id: this.currentBooking.booking_id,
            workflow_state: "IDLE",
          } as unknown as T,
        };
      }

      case "remember_preference": {
        const { key, value, memory_type, importance } = args as Record<string, string>;
        const cleanKey = (key || "").toLowerCase();
        // Remove existing memory with same key
        this.memories = this.memories.filter((m) => m.key !== cleanKey);
        this.memories.push({
          id: `mem-${Date.now().toString(36)}`,
          key: cleanKey,
          value,
          memory_type: memory_type || "TRAVEL_PREFERENCE",
          importance: importance || "MEDIUM",
        });
        return {
          status: "ok",
          data: { saved: true } as unknown as T,
        };
      }

      case "get_memories": {
        return {
          status: "ok",
          data: { memories: [...this.memories] } as unknown as T,
        };
      }

      case "forget_memory": {
        const { memory_id, key } = args as Record<string, string>;
        if (memory_id) {
          this.memories = this.memories.filter((m) => m.id !== memory_id);
        } else if (key) {
          this.memories = this.memories.filter((m) => m.key !== key.toLowerCase());
        }
        return {
          status: "ok",
          data: { forgotten: true } as unknown as T,
        };
      }

      case "retrieve_memory": {
        const { query } = args as Record<string, string>;
        const cleanQuery = (query || "").toLowerCase();
        const matched = this.memories.filter(
          (m) => cleanQuery.includes(m.key) || cleanQuery.includes(m.value.toLowerCase())
        );
        const results = matched.map((m) => ({
          key: m.key,
          value: m.value,
          relevance: 1.0,
          match_type: "structured",
        }));
        const context = results.map((r) => `- ${r.key}: ${r.value}`).join("\n");
        return {
          status: "ok",
          data: {
            context: context ? `User Preferences:\n${context}` : "",
            results,
          } as unknown as T,
        };
      }

      case "schedule_tatkal_booking": {
        const { booking_id } = args as { booking_id: string };
        const openingDate = new Date(Date.now() + 3600000); // 1 hour in future for testing
        const job: ScheduledJob = {
          job_id: `job-${Date.now().toString(36)}`,
          booking_id,
          status: "SCHEDULED",
          scheduled_for: openingDate.toISOString(),
          class: this.currentBooking.travel_class || "3A",
          quota: "TATKAL",
          route_summary: `${this.currentBooking.source} -> ${this.currentBooking.destination} (${this.currentBooking.train_number || "12674"})`,
        };
        this.scheduledJobs.push(job);
        return {
          status: "ok",
          data: {
            job_id: job.job_id,
            booking_id,
            status: job.status,
            scheduled_for: job.scheduled_for,
            class: job.class,
            quota: job.quota,
            route_summary: job.route_summary,
            is_duplicate: false,
          } as unknown as T,
        };
      }

      case "get_scheduled_jobs": {
        return {
          status: "ok",
          data: {
            jobs: this.scheduledJobs,
            count: this.scheduledJobs.length,
          } as unknown as T,
        };
      }

      case "get_scheduled_job": {
        const { job_id } = args as { job_id: string };
        const job = this.scheduledJobs.find((j) => j.job_id === job_id);
        if (!job) {
          return {
            status: "error",
            error: {
              code: "JOB_NOT_FOUND",
              message: `Scheduled job ${job_id} not found.`,
            },
          };
        }
        return {
          status: "ok",
          data: { job } as unknown as T,
        };
      }

      case "cancel_scheduled_job": {
        const { job_id } = args as { job_id: string };
        const job = this.scheduledJobs.find((j) => j.job_id === job_id);
        if (!job) {
          return {
            status: "error",
            error: {
              code: "JOB_NOT_FOUND",
              message: `Scheduled job ${job_id} not found.`,
            },
          };
        }
        job.status = "CANCELLED";
        return {
          status: "ok",
          data: {
            job_id,
            status: "CANCELLED",
            cancelled: true,
          } as unknown as T,
        };
      }

      // Phase 06 Browser Session Handoff Tools
      case "create_browser_handoff": {
        const { booking_id, scheduled_job_id } = args as {
          booking_id: string;
          scheduled_job_id?: string;
        };
        const expiresAt = new Date(Date.now() + 15 * 60 * 1000).toISOString();
        const sessionId = `session-${Date.now().toString(36)}`;
        const session: BrowserSession = {
          session_id: sessionId,
          booking_id,
          scheduled_job_id: scheduled_job_id || null,
          status: "READY",
          provider: "mock",
          expires_at: expiresAt,
          created_at: new Date().toISOString(),
          handoff: {
            type: "browser_session",
            token: `mock_token_${Date.now()}`,
            expires_at: expiresAt,
          },
          required_action: "OPEN_BROWSER_SESSION",
        };
        this.browserSessions.unshift(session);
        if (this.currentBooking.booking_id === booking_id) {
          this.currentBooking.workflow_state = "BOOKING_HANDOFF";
        }
        return {
          status: "ok",
          data: session as unknown as T,
        };
      }

      case "get_browser_session": {
        const { session_id } = args as { session_id: string };
        const session = this.browserSessions.find((s) => s.session_id === session_id);
        if (!session) {
          return {
            status: "error",
            error: {
              code: "BROWSER_SESSION_NOT_FOUND",
              message: `Browser session ${session_id} not found.`,
            },
          };
        }
        return {
          status: "ok",
          data: session as unknown as T,
        };
      }

      case "list_browser_sessions": {
        const { status, booking_id } = args as { status?: string; booking_id?: string };
        let filtered = [...this.browserSessions];
        if (status) filtered = filtered.filter((s) => s.status === status);
        if (booking_id) filtered = filtered.filter((s) => s.booking_id === booking_id);
        return {
          status: "ok",
          data: {
            sessions: filtered,
            count: filtered.length,
          } as unknown as T,
        };
      }

      case "close_browser_session": {
        const { session_id } = args as { session_id: string };
        const session = this.browserSessions.find((s) => s.session_id === session_id);
        if (!session) {
          return {
            status: "error",
            error: {
              code: "BROWSER_SESSION_NOT_FOUND",
              message: `Browser session ${session_id} not found.`,
            },
          };
        }
        session.status = "CLOSED";
        return {
          status: "ok",
          data: {
            session_id,
            closed: true,
          } as unknown as T,
        };
      }

      case "complete_browser_handoff": {
        const { session_id, result = "BOOKING_SUBMITTED" } = args as {
          session_id: string;
          result?: string;
        };
        const session = this.browserSessions.find((s) => s.session_id === session_id);
        if (!session) {
          return {
            status: "error",
            error: {
              code: "BROWSER_SESSION_NOT_FOUND",
              message: `Browser session ${session_id} not found.`,
            },
          };
        }
        session.status = result === "BOOKING_SUBMITTED" ? "COMPLETED" : "FAILED";
        if (this.currentBooking.booking_id === session.booking_id) {
          this.currentBooking.workflow_state = session.status === "COMPLETED" ? "COMPLETED" : "FAILED";
        }
        return {
          status: "ok",
          data: {
            session_id,
            status: session.status,
            result,
            completed: true,
          } as unknown as T,
        };
      }

      default:
        return {
          status: "error",
          error: {
            code: "UNKNOWN_TOOL",
            message: `Tool '${name}' is not recognized by the MCP server.`,
          },
        };
    }
  }
}

/**
 * Host PostMessage MCP Client.
 * When embedded in an MCP Host iframe, communicates via JSON-RPC 2.0.
 */
export class PostMessageMcpClient implements IMcpClient {
  private requestId = 0;
  private pendingRequests = new Map<
    number | string,
    { resolve: (val: any) => void; reject: (err: any) => void }
  >();

  constructor() {
    window.addEventListener("message", this.handleMessage.bind(this));
  }

  private handleMessage(event: MessageEvent) {
    const data = event.data;
    if (!data || typeof data !== "object") return;

    if (data.id !== undefined && this.pendingRequests.has(data.id)) {
      const { resolve, reject } = this.pendingRequests.get(data.id)!;
      this.pendingRequests.delete(data.id);

      if (data.error) {
        reject(data.error);
      } else {
        resolve(data.result);
      }
    }
  }

  async callTool<T>(name: string, args: Record<string, unknown>): Promise<McpResponse<T>> {
    const id = ++this.requestId;
    const message = {
      jsonrpc: "2.0",
      id,
      method: "tools/call",
      params: {
        name,
        arguments: args,
      },
    };

    return new Promise<McpResponse<T>>((resolve) => {
      // Timeout guard (10 seconds)
      const timer = setTimeout(() => {
        if (this.pendingRequests.has(id)) {
          this.pendingRequests.delete(id);
          resolve({
            status: "error",
            error: {
              code: "TIMEOUT",
              message: `Call to tool '${name}' timed out after 10 seconds.`,
            },
          });
        }
      }, 10000);

      this.pendingRequests.set(id, {
        resolve: (result) => {
          clearTimeout(timer);
          try {
            // Unpack content text if JSON stringified
            if (result?.content?.[0]?.text) {
              const parsed = JSON.parse(result.content[0].text);
              resolve(parsed as McpResponse<T>);
              return;
            }
            if (result?.structuredContent) {
              resolve(result.structuredContent as McpResponse<T>);
              return;
            }
            resolve(result as McpResponse<T>);
          } catch {
            resolve({
              status: "error",
              error: {
                code: "PARSE_ERROR",
                message: "Failed to parse tool execution response.",
              },
            });
          }
        },
        reject: (err) => {
          clearTimeout(timer);
          resolve({
            status: "error",
            error: {
              code: "HOST_RPC_ERROR",
              message: err?.message || String(err),
            },
          });
        },
      });

      window.parent.postMessage(message, "*");
    });
  }
}

/**
 * Creates the appropriate McpClient based on environment.
 */
export function getMcpClient(): IMcpClient {
  // If running embedded in an iframe with a parent window
  if (typeof window !== "undefined" && window.parent && window.parent !== window) {
    return new PostMessageMcpClient();
  }
  // Standalone preview or test fallback
  return new MockMcpClient();
}
