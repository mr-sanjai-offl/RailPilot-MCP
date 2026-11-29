/**
 * Typed MCP Tool functions invoked by the React UI.
 * Pure presentation wrapper delegating all execution to the MCP Server.
 */

import { IMcpClient, getMcpClient } from "./client";
import {
  Availability,
  BookingContext,
  BrowserSession,
  CloseBrowserSessionArgs,
  CompleteBrowserHandoffArgs,
  CreateBrowserHandoffArgs,
  ForgetMemoryArgs,
  GetAvailabilityArgs,
  GetBookingContextArgs,
  GetBrowserSessionArgs,
  GetPassengersArgs,
  ListBrowserSessionsArgs,
  McpResponse,
  Passenger,
  PrepareBookingArgs,
  RememberPreferenceArgs,
  SaveBookingArgs,
  ScheduledJob,
  SearchTrainsArgs,
  SelectPassengersArgs,
  SelectTrainArgs,
  SystemStatus,
  TrainResult,
  UserMemory,
} from "./types";

export class McpToolService {
  constructor(private client: IMcpClient = getMcpClient()) {}

  async getStatus(): Promise<McpResponse<SystemStatus>> {
    return this.client.callTool<SystemStatus>("railpilot_status", {});
  }

  async searchTrains(
    args: SearchTrainsArgs
  ): Promise<McpResponse<{ trains: TrainResult[] }>> {
    return this.client.callTool<{ trains: TrainResult[] }>("search_trains", {
      source: args.source,
      destination: args.destination,
      journey_date: args.journey_date,
      ...(args.travel_class && { travel_class: args.travel_class }),
      ...(args.quota && { quota: args.quota }),
    });
  }

  async getAvailability(
    args: GetAvailabilityArgs
  ): Promise<McpResponse<{ availability: Availability }>> {
    return this.client.callTool<{ availability: Availability }>("get_availability", {
      train_number: args.train_number,
      journey_date: args.journey_date,
      ...(args.travel_class && { travel_class: args.travel_class }),
      ...(args.quota && { quota: args.quota }),
    });
  }

  async getPassengers(
    args: GetPassengersArgs
  ): Promise<McpResponse<{ passengers: Passenger[] }>> {
    return this.client.callTool<{ passengers: Passenger[] }>("get_passengers", {
      user_id: args.user_id,
    });
  }

  async getBookingContext(
    args: GetBookingContextArgs
  ): Promise<McpResponse<BookingContext>> {
    return this.client.callTool<BookingContext>("get_booking_context", {
      booking_id: args.booking_id,
      user_id: args.user_id,
    });
  }

  async selectTrain(
    args: SelectTrainArgs
  ): Promise<McpResponse<BookingContext>> {
    return this.client.callTool<BookingContext>("select_train", {
      booking_id: args.booking_id,
      user_id: args.user_id,
      train_number: args.train_number,
      ...(args.travel_class && { travel_class: args.travel_class }),
      ...(args.quota && { quota: args.quota }),
    });
  }

  async selectPassengers(
    args: SelectPassengersArgs
  ): Promise<McpResponse<BookingContext>> {
    return this.client.callTool<BookingContext>("select_passengers", {
      booking_id: args.booking_id,
      user_id: args.user_id,
      passenger_ids: args.passenger_ids,
    });
  }

  async prepareBooking(
    args: PrepareBookingArgs
  ): Promise<McpResponse<{ booking_id: string; workflow_state: string; summary: any }>> {
    return this.client.callTool<{ booking_id: string; workflow_state: string; summary: any }>(
      "prepare_booking",
      {
        booking_id: args.booking_id,
        user_id: args.user_id,
      }
    );
  }

  async saveBooking(
    args: SaveBookingArgs
  ): Promise<McpResponse<{ booking_id: string; workflow_state: string }>> {
    return this.client.callTool<{ booking_id: string; workflow_state: string }>(
      "save_booking",
      {
        user_id: args.user_id,
        source: args.source,
        destination: args.destination,
        journey_date: args.journey_date,
        ...(args.travel_class && { travel_class: args.travel_class }),
        ...(args.quota && { quota: args.quota }),
      }
    );
  }

  async rememberPreference(
    args: RememberPreferenceArgs
  ): Promise<McpResponse<{ saved: boolean }>> {
    return this.client.callTool<{ saved: boolean }>("remember_preference", {
      user_id: args.user_id,
      key: args.key,
      value: args.value,
      ...(args.memory_type && { memory_type: args.memory_type }),
      ...(args.importance && { importance: args.importance }),
    });
  }

  async getMemories(
    userId: string
  ): Promise<McpResponse<{ memories: UserMemory[] }>> {
    return this.client.callTool<{ memories: UserMemory[] }>("get_memories", {
      user_id: userId,
    });
  }

  async forgetMemory(
    args: ForgetMemoryArgs
  ): Promise<McpResponse<{ forgotten: boolean }>> {
    return this.client.callTool<{ forgotten: boolean }>("forget_memory", {
      user_id: args.user_id,
      ...(args.memory_id && { memory_id: args.memory_id }),
      ...(args.key && { key: args.key }),
    });
  }

  async retrieveMemory(
    userId: string,
    query: string,
    limit: number = 5
  ): Promise<McpResponse<{ context: string; results: any[] }>> {
    return this.client.callTool<{ context: string; results: any[] }>("retrieve_memory", {
      user_id: userId,
      query,
      limit,
    });
  }

  // Phase 05 Tatkal Scheduler Tools
  async scheduleTatkal(
    bookingId: string,
    userId?: string
  ): Promise<McpResponse<{ job_id: string; status: string; scheduled_for: string; class: string; is_duplicate?: boolean }>> {
    return this.client.callTool<{ job_id: string; status: string; scheduled_for: string; class: string; is_duplicate?: boolean }>(
      "schedule_tatkal_booking",
      {
        booking_id: bookingId,
        ...(userId && { user_id: userId }),
      }
    );
  }

  async getScheduledJobs(
    userId: string,
    status?: string
  ): Promise<McpResponse<{ jobs: ScheduledJob[]; count: number }>> {
    return this.client.callTool<{ jobs: ScheduledJob[]; count: number }>("get_scheduled_jobs", {
      user_id: userId,
      ...(status && { status }),
    });
  }

  async getScheduledJob(
    jobId: string,
    userId: string
  ): Promise<McpResponse<{ job: ScheduledJob }>> {
    return this.client.callTool<{ job: ScheduledJob }>("get_scheduled_job", {
      job_id: jobId,
      user_id: userId,
    });
  }

  async cancelScheduledJob(
    jobId: string,
    userId: string
  ): Promise<McpResponse<{ job_id: string; status: string; cancelled: boolean }>> {
    return this.client.callTool<{ job_id: string; status: string; cancelled: boolean }>(
      "cancel_scheduled_job",
      {
        job_id: jobId,
        user_id: userId,
      }
    );
  }

  // Phase 06 Browser Session Tools
  async createBrowserHandoff(
    args: CreateBrowserHandoffArgs
  ): Promise<McpResponse<BrowserSession>> {
    return this.client.callTool<BrowserSession>("create_browser_handoff", {
      booking_id: args.booking_id,
      ...(args.user_id && { user_id: args.user_id }),
      ...(args.scheduled_job_id && { scheduled_job_id: args.scheduled_job_id }),
    });
  }

  async getBrowserSession(
    args: GetBrowserSessionArgs
  ): Promise<McpResponse<BrowserSession>> {
    return this.client.callTool<BrowserSession>("get_browser_session", {
      session_id: args.session_id,
      user_id: args.user_id,
    });
  }

  async listBrowserSessions(
    args: ListBrowserSessionsArgs
  ): Promise<McpResponse<{ sessions: BrowserSession[]; count: number }>> {
    return this.client.callTool<{ sessions: BrowserSession[]; count: number }>(
      "list_browser_sessions",
      {
        user_id: args.user_id,
        ...(args.status && { status: args.status }),
        ...(args.booking_id && { booking_id: args.booking_id }),
        ...(args.limit && { limit: args.limit }),
      }
    );
  }

  async closeBrowserSession(
    args: CloseBrowserSessionArgs
  ): Promise<McpResponse<{ session_id: string; closed: boolean }>> {
    return this.client.callTool<{ session_id: string; closed: boolean }>(
      "close_browser_session",
      {
        session_id: args.session_id,
        user_id: args.user_id,
      }
    );
  }

  async completeBrowserHandoff(
    args: CompleteBrowserHandoffArgs
  ): Promise<McpResponse<{ session_id: string; status: string; result: string; completed: boolean }>> {
    return this.client.callTool<{ session_id: string; status: string; result: string; completed: boolean }>(
      "complete_browser_handoff",
      {
        session_id: args.session_id,
        user_id: args.user_id,
        ...(args.result && { result: args.result }),
      }
    );
  }
}

export const defaultMcpTools = new McpToolService();
