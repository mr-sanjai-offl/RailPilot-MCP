import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SearchForm } from "../src/components/SearchForm";

describe("SearchForm Component", () => {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().split("T")[0];
  const initialValues = {
    source: "Erode",
    destination: "Chennai",
    journeyDate: tomorrow,
    travelClass: "3A",
    quota: "GENERAL",
  };

  it("renders search inputs and submit button", () => {
    render(<SearchForm initialValues={initialValues} onSubmit={vi.fn()} />);

    expect(screen.getByLabelText(/From Station/i)).toHaveValue("Erode");
    expect(screen.getByLabelText(/To Station/i)).toHaveValue("Chennai");
    expect(screen.getByLabelText(/Journey Date/i)).toHaveValue(tomorrow);
    expect(screen.getByRole("button", { name: /Search Trains/i })).toBeInTheDocument();
  });

  it("swaps origin and destination when swap button is clicked", () => {
    render(<SearchForm initialValues={initialValues} onSubmit={vi.fn()} />);

    const swapBtn = screen.getByTitle(/Swap Origin and Destination/i);
    fireEvent.click(swapBtn);

    expect(screen.getByLabelText(/From Station/i)).toHaveValue("Chennai");
    expect(screen.getByLabelText(/To Station/i)).toHaveValue("Erode");
  });

  it("triggers validation errors when fields are empty", () => {
    const onSubmit = vi.fn();
    render(
      <SearchForm
        initialValues={{ ...initialValues, source: "" }}
        onSubmit={onSubmit}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /Search Trains/i }));
    expect(screen.getByText(/Origin station is required/i)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("calls onSubmit with valid form data", () => {
    const onSubmit = vi.fn();
    render(<SearchForm initialValues={initialValues} onSubmit={onSubmit} />);

    fireEvent.click(screen.getByRole("button", { name: /Search Trains/i }));
    expect(onSubmit).toHaveBeenCalledWith(initialValues);
  });
});
