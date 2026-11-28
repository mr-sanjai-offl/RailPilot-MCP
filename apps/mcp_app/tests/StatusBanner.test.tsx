import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { StatusBanner } from "../src/components/StatusBanner";

describe("StatusBanner Component", () => {
  it("renders error code and user-friendly translated text", () => {
    render(
      <StatusBanner
        type="error"
        code="STATION_NOT_FOUND"
        message="Raw backend station error"
      />
    );

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText(/\[STATION_NOT_FOUND\]/i)).toBeInTheDocument();
    expect(screen.getByText(/Station not found/i)).toBeInTheDocument();
  });

  it("handles dismiss click event", () => {
    const onDismiss = vi.fn();
    render(
      <StatusBanner
        type="warning"
        message="Warning message"
        onDismiss={onDismiss}
      />
    );

    const closeBtn = screen.getByLabelText(/Dismiss message/i);
    fireEvent.click(closeBtn);
    expect(onDismiss).toHaveBeenCalled();
  });

  it("returns null if no code or message provided", () => {
    const { container } = render(<StatusBanner />);
    expect(container.firstChild).toBeNull();
  });
});
