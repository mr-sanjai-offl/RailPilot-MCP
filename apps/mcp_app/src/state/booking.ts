/**
 * Booking state management hook.
 * Encapsulates UI workflow transitions while delegating all authoritative
 * domain transitions to the MCP Tool Service.
 */

import { useCallback, useState } from "react";
import {
  Availability,
  BookingContext,
  McpErrorDetails,
  Passenger,
  TrainResult,
} from "../mcp/types";
import { McpToolService, defaultMcpTools } from "../mcp/tools";

export type FlowStep =
  | "SEARCH"
  | "TRAINS"
  | "AVAILABILITY"
  | "PASSENGERS"
  | "REVIEW"
  | "CONFIRMATION"
  | "HANDOFF";

export interface SearchFormData {
  source: string;
  destination: string;
  journeyDate: string;
  travelClass: string;
  quota: string;
}

export function useBookingFlow(
  tools: McpToolService = defaultMcpTools,
  defaultUserId: string = "00000000-0000-0000-0000-000000000001"
) {
  const [userId] = useState<string>(defaultUserId);
  const [step, setStep] = useState<FlowStep>("SEARCH");

  const [searchForm, setSearchForm] = useState<SearchFormData>({
    source: "Erode",
    destination: "Chennai",
    journeyDate: new Date(Date.now() + 86400000).toISOString().split("T")[0],
    travelClass: "3A",
    quota: "GENERAL",
  });

  const [trains, setTrains] = useState<TrainResult[]>([]);
  const [selectedTrain, setSelectedTrain] = useState<TrainResult | null>(null);
  const [availability, setAvailability] = useState<Availability | null>(null);
  const [passengers, setPassengers] = useState<Passenger[]>([]);
  const [selectedPassengerIds, setSelectedPassengerIds] = useState<string[]>([]);
  const [bookingContext, setBookingContext] = useState<BookingContext | null>(null);
  const [missingFields, setMissingFields] = useState<string[]>([]);

  const [loadingAction, setLoadingAction] = useState<string | null>(null);
  const [error, setError] = useState<McpErrorDetails | null>(null);

  const clearError = useCallback(() => setError(null), []);

  /**
   * STEP 1: Execute train search via search_trains MCP tool
   */
  const handleSearch = useCallback(
    async (formData: SearchFormData) => {
      setSearchForm(formData);
      setLoadingAction("searching");
      setError(null);

      try {
        const res = await tools.searchTrains({
          source: formData.source,
          destination: formData.destination,
          journey_date: formData.journeyDate,
          travel_class: formData.travelClass,
          quota: formData.quota,
        });

        if (res.status === "ok") {
          setTrains(res.data.trains || []);
          // Automatically save/initiate booking intent record
          const saveRes = await tools.saveBooking({
            user_id: userId,
            source: formData.source,
            destination: formData.destination,
            journey_date: formData.journeyDate,
            travel_class: formData.travelClass,
            quota: formData.quota,
          });

          if (saveRes.status === "ok") {
            setBookingContext({
              booking_id: saveRes.data.booking_id,
              workflow_state: "SEARCHING",
              source: formData.source,
              destination: formData.destination,
              journey_date: formData.journeyDate,
              travel_class: formData.travelClass,
              quota: formData.quota,
            });
          }
          setStep("TRAINS");
        } else if (res.status === "error") {
          setError(res.error);
        }
      } catch (err: any) {
        setError({
          code: "CLIENT_ERROR",
          message: err?.message || "Failed to execute search.",
        });
      } finally {
        setLoadingAction(null);
      }
    },
    [tools, userId]
  );

  /**
   * STEP 2: Select a train from search results
   */
  const handleSelectTrain = useCallback(
    async (train: TrainResult) => {
      setSelectedTrain(train);
      setLoadingAction("availability");
      setError(null);

      try {
        // Query seat availability
        const availRes = await tools.getAvailability({
          train_number: train.train_number,
          journey_date: searchForm.journeyDate,
          travel_class: searchForm.travelClass,
          quota: searchForm.quota,
        });

        if (availRes.status === "ok") {
          setAvailability(availRes.data.availability);
        } else if (availRes.status === "error") {
          setError(availRes.error);
        }

        // Commit train selection to server
        if (bookingContext?.booking_id) {
          await tools.selectTrain({
            booking_id: bookingContext.booking_id,
            user_id: userId,
            train_number: train.train_number,
            travel_class: searchForm.travelClass,
            quota: searchForm.quota,
          });
        }

        setStep("AVAILABILITY");
      } catch (err: any) {
        setError({
          code: "CLIENT_ERROR",
          message: err?.message || "Failed to retrieve train availability.",
        });
      } finally {
        setLoadingAction(null);
      }
    },
    [tools, searchForm, bookingContext, userId]
  );

  /**
   * STEP 3: Change class or quota on the availability panel
   */
  const handleUpdateAvailability = useCallback(
    async (newClass: string, newQuota: string) => {
      if (!selectedTrain) return;
      setLoadingAction("availability");
      setError(null);

      try {
        const availRes = await tools.getAvailability({
          train_number: selectedTrain.train_number,
          journey_date: searchForm.journeyDate,
          travel_class: newClass,
          quota: newQuota,
        });

        if (availRes.status === "ok") {
          setAvailability(availRes.data.availability);
          setSearchForm((prev) => ({
            ...prev,
            travelClass: newClass,
            quota: newQuota,
          }));

          if (bookingContext?.booking_id) {
            await tools.selectTrain({
              booking_id: bookingContext.booking_id,
              user_id: userId,
              train_number: selectedTrain.train_number,
              travel_class: newClass,
              quota: newQuota,
            });
          }
        } else if (availRes.status === "error") {
          setError(availRes.error);
        }
      } catch (err: any) {
        setError({
          code: "CLIENT_ERROR",
          message: err?.message || "Failed to update availability.",
        });
      } finally {
        setLoadingAction(null);
      }
    },
    [tools, selectedTrain, searchForm.journeyDate, bookingContext, userId]
  );

  /**
   * Transition to Passengers view & fetch user passenger profiles
   */
  const handleProceedToPassengers = useCallback(async () => {
    setLoadingAction("passengers");
    setError(null);

    try {
      const res = await tools.getPassengers({ user_id: userId });
      if (res.status === "ok") {
        setPassengers(res.data.passengers || []);
        setStep("PASSENGERS");
      } else if (res.status === "error") {
        setError(res.error);
      }
    } catch (err: any) {
      setError({
        code: "CLIENT_ERROR",
        message: err?.message || "Failed to load passengers.",
      });
    } finally {
      setLoadingAction(null);
    }
  }, [tools, userId]);

  /**
   * STEP 4: Toggle passenger selection
   */
  const handleTogglePassenger = useCallback((passengerId: string) => {
    setSelectedPassengerIds((prev) =>
      prev.includes(passengerId)
        ? prev.filter((id) => id !== passengerId)
        : [...prev, passengerId]
    );
  }, []);

  /**
   * Commit passenger selection & transition to Review
   */
  const handleConfirmPassengers = useCallback(async () => {
    if (selectedPassengerIds.length === 0) {
      setError({
        code: "VALIDATION_ERROR",
        message: "Please select at least one passenger.",
      });
      return;
    }

    if (!bookingContext?.booking_id) return;
    setLoadingAction("passengers");
    setError(null);

    try {
      const res = await tools.selectPassengers({
        booking_id: bookingContext.booking_id,
        user_id: userId,
        passenger_ids: selectedPassengerIds,
      });

      if (res.status === "ok") {
        setBookingContext((prev) =>
          prev
            ? {
                ...prev,
                workflow_state: "PASSENGERS_READY",
                passenger_ids: selectedPassengerIds,
                passenger_count: selectedPassengerIds.length,
              }
            : null
        );
        setStep("REVIEW");
      } else if (res.status === "error") {
        setError(res.error);
      }
    } catch (err: any) {
      setError({
        code: "CLIENT_ERROR",
        message: err?.message || "Failed to save passengers.",
      });
    } finally {
      setLoadingAction(null);
    }
  }, [tools, bookingContext, userId, selectedPassengerIds]);

  /**
   * STEP 5: Prepare booking review via prepare_booking MCP tool
   */
  const handlePrepareBooking = useCallback(async () => {
    if (!bookingContext?.booking_id) return;
    setLoadingAction("preparing");
    setError(null);
    setMissingFields([]);

    try {
      const res = await tools.prepareBooking({
        booking_id: bookingContext.booking_id,
        user_id: userId,
      });

      if (res.status === "ok") {
        setBookingContext((prev) =>
          prev ? { ...prev, workflow_state: "REVIEW" } : null
        );
        setStep("CONFIRMATION");
      } else if (res.status === "incomplete") {
        setMissingFields(res.missing || []);
        setError({
          code: "VALIDATION_ERROR",
          message: `Booking details incomplete. Missing required fields: ${res.missing.join(", ")}.`,
        });
      } else if (res.status === "error") {
        setError(res.error);
      }
    } catch (err: any) {
      setError({
        code: "CLIENT_ERROR",
        message: err?.message || "Failed to prepare booking.",
      });
    } finally {
      setLoadingAction(null);
    }
  }, [tools, bookingContext, userId]);

  /**
   * STEP 7: Explicit Human Confirmation handoff
   */
  const handleConfirmHandoff = useCallback(async () => {
    setLoadingAction("handoff");
    setError(null);

    try {
      // Simulate confirmation handshake
      await new Promise((r) => setTimeout(r, 400));
      setBookingContext((prev) =>
        prev ? { ...prev, workflow_state: "BOOKING_HANDOFF" } : null
      );
      setStep("HANDOFF");
    } finally {
      setLoadingAction(null);
    }
  }, []);

  /**
   * Reset booking flow
   */
  const handleReset = useCallback(() => {
    setStep("SEARCH");
    setSelectedTrain(null);
    setAvailability(null);
    setSelectedPassengerIds([]);
    setBookingContext(null);
    setMissingFields([]);
    setError(null);
  }, []);

  return {
    userId,
    step,
    setStep,
    searchForm,
    trains,
    selectedTrain,
    availability,
    passengers,
    selectedPassengerIds,
    bookingContext,
    missingFields,
    loadingAction,
    error,
    clearError,
    handleSearch,
    handleSelectTrain,
    handleUpdateAvailability,
    handleProceedToPassengers,
    handleTogglePassenger,
    handleConfirmPassengers,
    handlePrepareBooking,
    handleConfirmHandoff,
    handleReset,
  };
}
