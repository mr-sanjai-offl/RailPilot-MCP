import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { PreferencesModal } from "../src/components/PreferencesModal";
import { McpToolService } from "../src/mcp/tools";
import { UserMemory } from "../src/mcp/types";

describe("PreferencesModal Component", () => {
  const sampleMemories: UserMemory[] = [
    {
      id: "mem-1",
      key: "preferred_berth",
      value: "LOWER",
      memory_type: "TRAVEL_PREFERENCE",
      importance: "HIGH",
    },
    {
      id: "mem-2",
      key: "preferred_class",
      value: "3A",
      memory_type: "TRAVEL_PREFERENCE",
      importance: "NORMAL",
    },
  ];

  const mockToolService: Partial<McpToolService> = {
    getMemories: vi.fn().mockResolvedValue({ status: "ok", data: { memories: sampleMemories } }),
    forgetMemory: vi.fn().mockResolvedValue({ status: "ok", data: { forgotten: true } }),
    rememberPreference: vi.fn().mockResolvedValue({
      status: "ok",
      data: {
        saved: true,
      },
    }),
  };

  it("does not render when isOpen is false", () => {
    const { container } = render(
      <PreferencesModal
        isOpen={false}
        onClose={vi.fn()}
        toolService={mockToolService as McpToolService}
        userId="user-123"
      />
    );
    expect(container.firstChild).toBeNull();
  });

  it("renders preferences and allows forgetting a preference", async () => {
    render(
      <PreferencesModal
        isOpen={true}
        onClose={vi.fn()}
        toolService={mockToolService as McpToolService}
        userId="user-123"
      />
    );

    await waitFor(() => {
      expect(screen.getByText("preferred_berth")).toBeInTheDocument();
      expect(screen.getByText("LOWER")).toBeInTheDocument();
      expect(screen.getByText("preferred_class")).toBeInTheDocument();
    });

    const forgetBtn = screen.getByRole("button", { name: "Forget preferred_berth" });
    fireEvent.click(forgetBtn);

    await waitFor(() => {
      expect(mockToolService.forgetMemory).toHaveBeenCalledWith({
        user_id: "user-123",
        key: "preferred_berth",
      });
    });
  });

  it("allows adding a new preference", async () => {
    render(
      <PreferencesModal
        isOpen={true}
        onClose={vi.fn()}
        toolService={mockToolService as McpToolService}
        userId="user-123"
      />
    );

    await waitFor(() => {
      expect(screen.getByText("preferred_berth")).toBeInTheDocument();
    });

    const keyInput = screen.getByRole("textbox", { name: "Preference key" });
    const valInput = screen.getByRole("textbox", { name: "Preference value" });

    fireEvent.change(keyInput, { target: { value: "preferred_quota" } });
    fireEvent.change(valInput, { target: { value: "GENERAL" } });

    const saveBtn = screen.getByRole("button", { name: "Save Preference" });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(mockToolService.rememberPreference).toHaveBeenCalledWith({
        user_id: "user-123",
        key: "preferred_quota",
        value: "GENERAL",
        memory_type: "TRAVEL_PREFERENCE",
      });
    });
  });
});
