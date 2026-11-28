/**
 * Presentation formatters and user-friendly error normalization.
 */

export function formatDuration(minutes: number): string {
  if (isNaN(minutes) || minutes <= 0) return "0m";
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (hours === 0) return `${mins}m`;
  if (mins === 0) return `${hours}h`;
  return `${hours}h ${mins}m`;
}

export function formatCurrency(amount?: number | null): string {
  if (amount === undefined || amount === null || isNaN(amount)) return "—";
  return `₹${amount.toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatDate(dateStr: string): string {
  if (!dateStr) return "";
  try {
    const parts = dateStr.split("-");
    if (parts.length === 3) {
      const year = parseInt(parts[0], 10);
      const month = parseInt(parts[1], 10) - 1;
      const day = parseInt(parts[2], 10);
      const date = new Date(year, month, day);
      return date.toLocaleDateString("en-IN", {
        weekday: "short",
        day: "numeric",
        month: "short",
        year: "numeric",
      });
    }
    return dateStr;
  } catch {
    return dateStr;
  }
}

export function formatState(state?: string): string {
  if (!state) return "Initial";
  return state
    .toLowerCase()
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function getUserFriendlyErrorMessage(
  code?: string,
  rawMessage?: string
): string {
  if (!code) return rawMessage || "An unknown error occurred.";

  switch (code) {
    case "STATION_NOT_FOUND":
      return "Station not found. Try another station name or railway code (e.g. Erode, Chennai Central, MAS, ED).";
    case "TRAIN_NOT_FOUND":
      return "The requested train was not found on this route. Please re-run your search.";
    case "AVAILABILITY_UNAVAILABLE":
      return "Seat availability could not be retrieved for this date and quota.";
    case "PASSENGER_NOT_FOUND":
      return "Selected passenger profile not found or could not be loaded.";
    case "BOOKING_NOT_FOUND":
      return "Booking record not found. Please initiate a new search.";
    case "INVALID_STATE_TRANSITION":
      return "Action rejected: this transition is not permitted in the current booking state.";
    case "UNAUTHORIZED_RESOURCE":
      return "Access denied: you do not have permission to view or modify this resource.";
    case "VALIDATION_ERROR":
      return rawMessage || "Please verify your input fields.";
    case "PROVIDER_ERROR":
      return "Railway backend provider unavailable. Please retry in a few moments.";
    case "TIMEOUT":
      return "The MCP server took too long to respond. Please retry.";
    default:
      return rawMessage || `Error (${code}): please try again.`;
  }
}
