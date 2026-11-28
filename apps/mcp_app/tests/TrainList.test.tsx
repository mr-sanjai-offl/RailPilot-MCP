import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TrainList } from "../src/components/TrainList";
import { TrainResult } from "../src/mcp/types";

describe("TrainList Component", () => {
  const sampleTrains: TrainResult[] = [
    {
      train_number: "12674",
      train_name: "Cheran Express",
      source: "ED",
      destination: "MAS",
      departure: "22:50",
      arrival: "07:00",
      duration_minutes: 490,
    },
    {
      train_number: "12676",
      train_name: "Kovai Express",
      source: "ED",
      destination: "MAS",
      departure: "16:05",
      arrival: "22:50",
      duration_minutes: 405,
    },
  ];

  it("renders empty state when no trains are returned", () => {
    const onBack = vi.fn();
    render(
      <TrainList
        trains={[]}
        onSelectTrain={vi.fn()}
        onBackToSearch={onBack}
      />
    );

    expect(screen.getByRole("heading", { name: /No trains found/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Back to Search/i }));
    expect(onBack).toHaveBeenCalled();
  });

  it("renders train cards with timing and select buttons", () => {
    const onSelect = vi.fn();
    render(
      <TrainList
        trains={sampleTrains}
        onSelectTrain={onSelect}
        onBackToSearch={vi.fn()}
      />
    );

    expect(screen.getByText("Cheran Express")).toBeInTheDocument();
    expect(screen.getByText("Kovai Express")).toBeInTheDocument();
    expect(screen.getByText("8h 10m")).toBeInTheDocument();

    const selectButtons = screen.getAllByRole("button", { name: /Select Train/i });
    expect(selectButtons.length).toBe(2);

    fireEvent.click(selectButtons[0]);
    expect(onSelect).toHaveBeenCalledWith(sampleTrains[0]);
  });
});
