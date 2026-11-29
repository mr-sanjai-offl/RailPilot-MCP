import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { BrowserSessionPanel } from "../src/components/BrowserSessionPanel";
import { McpToolService } from "../src/mcp/tools";
import { BookingContext, BrowserSession } from "../src/mcp/types";

describe("BrowserSessionPanel Component", () => {
  const expiresAt = new Date(Date.now() + 15 * 60 * 1000).toISOString(); // 15 mins in future

  const sampleSession: BrowserSession = {
    session_id: "session-1",
    booking_id: "book-1",
    status: "USER_ACTION_REQUIRED",
    expires_at: expiresAt,
    created_at: new Date().toISOString(),
    handoff: {
      type: "BROWSER_HANDOFF",
      token: "mock_token_abc",
      expires_at: expiresAt,
    },
    required_action: "Complete railway login and payment",
  };

  const sampleBookingContext: BookingContext = {
    booking_id: "book-1",
    workflow_state: "BOOKING_HANDOFF",
    source: "ED",
    destination: "MAS",
    train_number: "12674",
    journey_date: "2026-12-01",
    travel_class: "3A",
    quota: "GN",
    passenger_count: 2,
  };

  const mockToolService: Partial<McpToolService> = {
    listBrowserSessions: vi.fn().mockResolvedValue({
      status: "ok",
      data: { sessions: [sampleSession], count: 1 },
    }),
    createBrowserHandoff: vi.fn().mockResolvedValue({
      status: "ok",
      data: {
        session_id: "session-2",
        booking_id: "book-1",
        status: "USER_ACTION_REQUIRED",
        expires_at: expiresAt,
        created_at: new Date().toISOString(),
        handoff: {
          type: "BROWSER_HANDOFF",
          token: "mock_token_xyz",
          expires_at: expiresAt,
        },
      },
    }),
    closeBrowserSession: vi.fn().mockResolvedValue({
      status: "ok",
      data: {
        session_id: "session-1",
        status: "CLOSED",
        closed: true,
      },
    }),
    completeBrowserHandoff: vi.fn().mockResolvedValue({
      status: "ok",
      data: {
        session_id: "session-1",
        status: "COMPLETED",
        result: "BOOKING_SUBMITTED",
        completed: true,
      },
    }),
  };

  it("renders active session with human action banner and countdown", async () => {
    render(
      <BrowserSessionPanel
        toolService={mockToolService as McpToolService}
        userId="user-123"
        bookingContext={sampleBookingContext}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Browser Session Handoff/i)).toBeInTheDocument();
      expect(screen.getByText(/Human Action Required/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/RailPilot prepares your booking details/i)).toBeInTheDocument();
    expect(screen.getByText(/ED → MAS/i)).toBeInTheDocument();
    expect(screen.getByText(/Train: 12674/i)).toBeInTheDocument();
  });

  it("triggers complete browser handoff when completion button is clicked", async () => {
    render(
      <BrowserSessionPanel
        toolService={mockToolService as McpToolService}
        userId="user-123"
        bookingContext={sampleBookingContext}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Mark Booking Completed/i)).toBeInTheDocument();
    });

    const completeBtn = screen.getByText(/Mark Booking Completed/i);
    fireEvent.click(completeBtn);

    await waitFor(() => {
      expect(mockToolService.completeBrowserHandoff).toHaveBeenCalledWith({
        session_id: "session-1",
        user_id: "user-123",
        result: "BOOKING_SUBMITTED",
      });
      expect(screen.getByText(/Booking completed! Handoff finalized/i)).toBeInTheDocument();
    });
  });

  it("triggers close browser session when cancel button is clicked", async () => {
    render(
      <BrowserSessionPanel
        toolService={mockToolService as McpToolService}
        userId="user-123"
        bookingContext={sampleBookingContext}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Close Session/i)).toBeInTheDocument();
    });

    const closeBtn = screen.getByText(/Close Session/i);
    fireEvent.click(closeBtn);

    await waitFor(() => {
      expect(mockToolService.closeBrowserSession).toHaveBeenCalledWith({
        session_id: "session-1",
        user_id: "user-123",
      });
      expect(screen.getByText(/Browser handoff session closed/i)).toBeInTheDocument();
    });
  });

  it("renders empty state and allows creating new handoff session", async () => {
    const emptyToolService: Partial<McpToolService> = {
      listBrowserSessions: vi.fn().mockResolvedValue({
        status: "ok",
        data: { sessions: [], count: 0 },
      }),
      createBrowserHandoff: vi.fn().mockResolvedValue({
        status: "ok",
        data: {
          session_id: "session-new",
          booking_id: "book-1",
          status: "USER_ACTION_REQUIRED",
          expires_at: expiresAt,
          created_at: new Date().toISOString(),
          handoff: {
            type: "BROWSER_HANDOFF",
            token: "tok123",
            expires_at: expiresAt,
          },
        },
      }),
    };

    render(
      <BrowserSessionPanel
        toolService={emptyToolService as McpToolService}
        userId="user-123"
        bookingContext={sampleBookingContext}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Create Browser Handoff Session/i)).toBeInTheDocument();
    });

    const createBtn = screen.getByText(/Create Browser Handoff Session/i);
    fireEvent.click(createBtn);

    await waitFor(() => {
      expect(emptyToolService.createBrowserHandoff).toHaveBeenCalledWith({
        booking_id: "book-1",
        user_id: "user-123",
      });
    });
  });
});
