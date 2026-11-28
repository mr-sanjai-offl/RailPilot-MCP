import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TatkalScheduler } from "../src/components/TatkalScheduler";
import { McpToolService } from "../src/mcp/tools";
import { BookingContext, ScheduledJob } from "../src/mcp/types";

describe("TatkalScheduler Component", () => {
  const futureOpening = new Date(Date.now() + 3600000).toISOString(); // 1 hour in future

  const sampleJobs: ScheduledJob[] = [
    {
      job_id: "job-1",
      booking_id: "book-1",
      status: "SCHEDULED",
      scheduled_for: futureOpening,
      class: "3A",
      quota: "TATKAL",
      route_summary: "ED -> MAS (12674)",
    },
    {
      job_id: "job-2",
      booking_id: "book-2",
      status: "USER_ACTION_REQUIRED",
      scheduled_for: new Date(Date.now() - 60000).toISOString(),
      class: "SL",
      quota: "TATKAL",
      route_summary: "CBE -> SBC (12678)",
    },
  ];

  const mockToolService: Partial<McpToolService> = {
    getScheduledJobs: vi.fn().mockResolvedValue({
      status: "ok",
      data: { jobs: sampleJobs, count: sampleJobs.length },
    }),
    cancelScheduledJob: vi.fn().mockResolvedValue({
      status: "ok",
      data: { job_id: "job-1", status: "CANCELLED", cancelled: true },
    }),
    scheduleTatkal: vi.fn().mockResolvedValue({
      status: "ok",
      data: {
        job_id: "job-3",
        booking_id: "book-active",
        status: "SCHEDULED",
        scheduled_for: futureOpening,
        class: "3A",
        is_duplicate: false,
      },
    }),
  };

  it("renders scheduled jobs with countdown and status badges", async () => {
    render(
      <TatkalScheduler
        toolService={mockToolService as McpToolService}
        userId="user-123"
      />
    );

    await waitFor(() => {
      expect(screen.getByText("ED -> MAS (12674)")).toBeInTheDocument();
      expect(screen.getByText("SCHEDULED")).toBeInTheDocument();
      expect(screen.getByText("USER_ACTION_REQUIRED")).toBeInTheDocument();
      expect(screen.getByText(/Opening in:/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/Human authorization required/i)).toBeInTheDocument();
  });

  it("allows cancelling a scheduled job", async () => {
    render(
      <TatkalScheduler
        toolService={mockToolService as McpToolService}
        userId="user-123"
      />
    );

    await waitFor(() => {
      expect(screen.getByText("ED -> MAS (12674)")).toBeInTheDocument();
    });

    const cancelButtons = screen.getAllByRole("button", { name: /Cancel/i });
    fireEvent.click(cancelButtons[0]);

    await waitFor(() => {
      expect(mockToolService.cancelScheduledJob).toHaveBeenCalledWith("job-1", "user-123");
    });
  });

  it("shows schedule button when active booking has Tatkal quota", async () => {
    const bookingContext: BookingContext = {
      booking_id: "book-active",
      workflow_state: "REVIEW",
      journey_date: "2026-12-15",
      source: "ED",
      destination: "MAS",
      travel_class: "3A",
      quota: "TATKAL",
      train_number: "12674",
    };

    render(
      <TatkalScheduler
        toolService={mockToolService as McpToolService}
        userId="user-123"
        bookingContext={bookingContext}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Schedule for Tatkal Opening/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Schedule for Tatkal Opening/i }));

    await waitFor(() => {
      expect(mockToolService.scheduleTatkal).toHaveBeenCalledWith("book-active", "user-123");
    });
  });

  it("displays empty state when no scheduled jobs exist", async () => {
    const emptyToolService: Partial<McpToolService> = {
      getScheduledJobs: vi.fn().mockResolvedValue({
        status: "ok",
        data: { jobs: [], count: 0 },
      }),
    };

    render(
      <TatkalScheduler
        toolService={emptyToolService as McpToolService}
        userId="user-123"
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/No active Tatkal jobs scheduled/i)).toBeInTheDocument();
    });
  });
});
