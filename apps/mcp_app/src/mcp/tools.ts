/**
 * Typed MCP Tool functions invoked by the React UI.
 * Pure presentation wrapper delegating all execution to the MCP Server.
 */

import { IMcpClient, getMcpClient } from "./client";
import {
  Availability,
  BookingContext,
  GetAvailabilityArgs,
  GetBookingContextArgs,
  GetPassengersArgs,
  McpResponse,
  Passenger,
  PrepareBookingArgs,
  SaveBookingArgs,
  SearchTrainsArgs,
  SelectPassengersArgs,
  SelectTrainArgs,
  SystemStatus,
  TrainResult,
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
}

export const defaultMcpTools = new McpToolService();
