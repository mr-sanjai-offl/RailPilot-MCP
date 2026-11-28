import React, { useState } from "react";
import { SearchFormData } from "../state/booking";
import { validateSearchForm } from "../utils/validators";

interface SearchFormProps {
  initialValues: SearchFormData;
  onSubmit: (formData: SearchFormData) => void;
  isLoading?: boolean;
}

const CLASSES = [
  { value: "3A", label: "AC 3 Tier (3A)" },
  { value: "2A", label: "AC 2 Tier (2A)" },
  { value: "1A", label: "AC First Class (1A)" },
  { value: "SL", label: "Sleeper (SL)" },
  { value: "CC", label: "AC Chair Car (CC)" },
  { value: "2S", label: "Second Sitting (2S)" },
  { value: "3E", label: "AC 3 Economy (3E)" },
  { value: "EC", label: "Executive Chair Car (EC)" },
];

const QUOTAS = [
  { value: "GENERAL", label: "General (GN)" },
  { value: "TATKAL", label: "Tatkal (TQ)" },
  { value: "PREMIUM_TATKAL", label: "Premium Tatkal (PT)" },
  { value: "LADIES", label: "Ladies (LD)" },
  { value: "SENIOR_CITIZEN", label: "Senior Citizen (SS)" },
];

export const SearchForm: React.FC<SearchFormProps> = ({
  initialValues,
  onSubmit,
  isLoading = false,
}) => {
  const [form, setForm] = useState<SearchFormData>(initialValues);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleSwap = () => {
    setForm((prev) => ({
      ...prev,
      source: prev.destination,
      destination: prev.source,
    }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const validation = validateSearchForm(
      form.source,
      form.destination,
      form.journeyDate
    );

    if (!validation.isValid) {
      setErrors(validation.errors);
      return;
    }

    setErrors({});
    onSubmit(form);
  };

  const todayStr = new Date().toISOString().split("T")[0];
  const maxDate = new Date();
  maxDate.setDate(maxDate.getDate() + 120);
  const maxDateStr = maxDate.toISOString().split("T")[0];

  return (
    <form className="search-form-card" onSubmit={handleSubmit} noValidate>
      <div className="card-header">
        <h2 className="card-title">Search Trains</h2>
        <p className="card-description">
          Find available Indian Railways trains across key junctions and routes.
        </p>
      </div>

      <div className="form-grid">
        {/* Source Station */}
        <div className="form-group">
          <label htmlFor="source-input" className="form-label">
            From Station <span className="required-star">*</span>
          </label>
          <input
            id="source-input"
            type="text"
            className={`form-input ${errors.source ? "input-error" : ""}`}
            placeholder="e.g. Erode (ED)"
            value={form.source}
            onChange={(e) =>
              setForm((p) => ({ ...p, source: e.target.value }))
            }
            disabled={isLoading}
            autoComplete="off"
            aria-required="true"
            aria-invalid={!!errors.source}
            aria-describedby={errors.source ? "source-error" : undefined}
          />
          {errors.source && (
            <span id="source-error" className="error-text" role="alert">
              {errors.source}
            </span>
          )}
        </div>

        {/* Swap Button */}
        <div className="swap-btn-container">
          <button
            type="button"
            className="btn-swap"
            onClick={handleSwap}
            disabled={isLoading}
            title="Swap Origin and Destination"
            aria-label="Swap Origin and Destination"
          >
            ⇄
          </button>
        </div>

        {/* Destination Station */}
        <div className="form-group">
          <label htmlFor="destination-input" className="form-label">
            To Station <span className="required-star">*</span>
          </label>
          <input
            id="destination-input"
            type="text"
            className={`form-input ${errors.destination ? "input-error" : ""}`}
            placeholder="e.g. Chennai Central (MAS)"
            value={form.destination}
            onChange={(e) =>
              setForm((p) => ({ ...p, destination: e.target.value }))
            }
            disabled={isLoading}
            autoComplete="off"
            aria-required="true"
            aria-invalid={!!errors.destination}
            aria-describedby={errors.destination ? "destination-error" : undefined}
          />
          {errors.destination && (
            <span id="destination-error" className="error-text" role="alert">
              {errors.destination}
            </span>
          )}
        </div>

        {/* Journey Date */}
        <div className="form-group">
          <label htmlFor="date-input" className="form-label">
            Journey Date <span className="required-star">*</span>
          </label>
          <input
            id="date-input"
            type="date"
            className={`form-input ${errors.journeyDate ? "input-error" : ""}`}
            min={todayStr}
            max={maxDateStr}
            value={form.journeyDate}
            onChange={(e) =>
              setForm((p) => ({ ...p, journeyDate: e.target.value }))
            }
            disabled={isLoading}
            aria-required="true"
            aria-invalid={!!errors.journeyDate}
            aria-describedby={errors.journeyDate ? "date-error" : undefined}
          />
          {errors.journeyDate && (
            <span id="date-error" className="error-text" role="alert">
              {errors.journeyDate}
            </span>
          )}
        </div>

        {/* Travel Class */}
        <div className="form-group">
          <label htmlFor="class-select" className="form-label">
            Class
          </label>
          <select
            id="class-select"
            className="form-select"
            value={form.travelClass}
            onChange={(e) =>
              setForm((p) => ({ ...p, travelClass: e.target.value }))
            }
            disabled={isLoading}
          >
            {CLASSES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </div>

        {/* Quota */}
        <div className="form-group">
          <label htmlFor="quota-select" className="form-label">
            Quota
          </label>
          <select
            id="quota-select"
            className="form-select"
            value={form.quota}
            onChange={(e) =>
              setForm((p) => ({ ...p, quota: e.target.value }))
            }
            disabled={isLoading}
          >
            {QUOTAS.map((q) => (
              <option key={q.value} value={q.value}>
                {q.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="form-actions">
        <button
          type="submit"
          className="btn btn-primary btn-block"
          disabled={isLoading}
        >
          {isLoading ? "Searching Trains..." : "Search Trains"}
        </button>
      </div>
    </form>
  );
};
