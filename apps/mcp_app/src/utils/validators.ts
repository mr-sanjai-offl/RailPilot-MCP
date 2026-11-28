/**
 * Search and domain input validation rules.
 */

export interface ValidationResult {
  isValid: boolean;
  errors: Record<string, string>;
}

export function validateSearchForm(
  source: string,
  destination: string,
  journeyDate: string
): ValidationResult {
  const errors: Record<string, string> = {};

  const cleanSrc = (source || "").trim();
  const cleanDst = (destination || "").trim();

  if (!cleanSrc) {
    errors.source = "Origin station is required.";
  } else if (cleanSrc.length < 2) {
    errors.source = "Origin station code/name must be at least 2 characters.";
  }

  if (!cleanDst) {
    errors.destination = "Destination station is required.";
  } else if (cleanDst.length < 2) {
    errors.destination = "Destination station code/name must be at least 2 characters.";
  }

  if (
    cleanSrc &&
    cleanDst &&
    cleanSrc.toUpperCase() === cleanDst.toUpperCase()
  ) {
    errors.destination = "Origin and destination stations cannot be the same.";
  }

  if (!journeyDate) {
    errors.journeyDate = "Journey date is required.";
  } else {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const parts = journeyDate.split("-");
    if (parts.length === 3) {
      const year = parseInt(parts[0], 10);
      const month = parseInt(parts[1], 10) - 1;
      const day = parseInt(parts[2], 10);
      const selectedDate = new Date(year, month, day);

      if (selectedDate < today) {
        errors.journeyDate = "Journey date cannot be in the past.";
      } else {
        const maxFutureDate = new Date(today);
        maxFutureDate.setDate(maxFutureDate.getDate() + 120);

        if (selectedDate > maxFutureDate) {
          errors.journeyDate = "Journey date cannot exceed 120 days in advance (ARP limit).";
        }
      }
    } else {
      errors.journeyDate = "Invalid date format. Use YYYY-MM-DD.";
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors,
  };
}
