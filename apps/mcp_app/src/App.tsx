import React, { useEffect, useState } from "react";
import { AppShell } from "./components/AppShell";
import { BookingProgress } from "./components/BookingProgress";
import { StatusBanner } from "./components/StatusBanner";
import { LoadingState } from "./components/LoadingState";
import { SearchForm } from "./components/SearchForm";
import { TrainList } from "./components/TrainList";
import { AvailabilityPanel } from "./components/AvailabilityPanel";
import { PassengerList } from "./components/PassengerList";
import { BookingReview } from "./components/BookingReview";
import { PreferencesModal } from "./components/PreferencesModal";
import { TatkalScheduler } from "./components/TatkalScheduler";
import { BrowserSessionPanel } from "./components/BrowserSessionPanel";
import { useBookingFlow } from "./state/booking";
import { McpToolService, defaultMcpTools } from "./mcp/tools";
import "./styles.css";

interface AppProps {
  toolService?: McpToolService;
  userId?: string;
}

export const App: React.FC<AppProps> = ({
  toolService = defaultMcpTools,
  userId = "00000000-0000-0000-0000-000000000001",
}) => {
  const {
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
  } = useBookingFlow(toolService, userId);

  const [serviceStatus, setServiceStatus] = useState<"ready" | "degraded" | "not_ready">("ready");
  const [isPreferencesOpen, setIsPreferencesOpen] = useState(false);
  const [isSchedulerOpen, setIsSchedulerOpen] = useState(false);
  const [isBrowserSessionOpen, setIsBrowserSessionOpen] = useState(false);

  // Probe MCP status on initial mount
  useEffect(() => {
    let mounted = true;
    toolService
      .getStatus()
      .then((res) => {
        if (mounted && res.status === "ok") {
          setServiceStatus(res.data.status);
        }
      })
      .catch(() => {
        if (mounted) setServiceStatus("degraded");
      });
    return () => {
      mounted = false;
    };
  }, [toolService]);

  return (
    <AppShell
      serviceStatus={serviceStatus}
      onReset={handleReset}
      onOpenPreferences={() => setIsPreferencesOpen(true)}
      onToggleScheduler={() => setIsSchedulerOpen((prev) => !prev)}
      isSchedulerActive={isSchedulerOpen}
      onToggleBrowserSession={() => setIsBrowserSessionOpen((prev) => !prev)}
      isBrowserSessionActive={isBrowserSessionOpen || step === "HANDOFF"}
    >
      {/* 0. Tatkal Automation Scheduler Drawer / Card */}
      {isSchedulerOpen && (
        <TatkalScheduler
          toolService={toolService}
          userId={userId}
          bookingContext={bookingContext}
          onOpenBrowserSession={() => setIsBrowserSessionOpen(true)}
        />
      )}

      {/* 0.1 Browser Session Handoff Panel */}
      {(isBrowserSessionOpen || step === "HANDOFF") && (
        <BrowserSessionPanel
          toolService={toolService}
          userId={userId}
          bookingContext={bookingContext}
          onClose={() => setIsBrowserSessionOpen(false)}
        />
      )}

      {/* 1. Visual Stepper matching engine state */}
      <BookingProgress
        currentStep={step}
        workflowState={bookingContext?.workflow_state}
      />

      {/* 2. Global Error / Alert Banner */}
      {error && (
        <StatusBanner
          type="error"
          code={error.code}
          message={error.message}
          onDismiss={clearError}
        />
      )}

      {/* 3. Global Loading State overlay or block */}
      {loadingAction && <LoadingState action={loadingAction} />}

      {/* 4. Active Step Views */}
      {!loadingAction && step === "SEARCH" && (
        <SearchForm
          initialValues={searchForm}
          onSubmit={handleSearch}
          isLoading={loadingAction === "searching"}
        />
      )}

      {!loadingAction && step === "TRAINS" && (
        <TrainList
          trains={trains}
          onSelectTrain={handleSelectTrain}
          selectedTrainNumber={selectedTrain?.train_number}
          onBackToSearch={() => setStep("SEARCH")}
          isLoading={loadingAction === "availability"}
        />
      )}

      {!loadingAction && step === "AVAILABILITY" && selectedTrain && (
        <AvailabilityPanel
          train={selectedTrain}
          availability={availability}
          selectedClass={searchForm.travelClass}
          selectedQuota={searchForm.quota}
          onUpdateClassQuota={handleUpdateAvailability}
          onProceedToPassengers={handleProceedToPassengers}
          onChangeTrain={() => setStep("TRAINS")}
          isLoading={loadingAction === "availability"}
        />
      )}

      {!loadingAction && step === "PASSENGERS" && (
        <PassengerList
          passengers={passengers}
          selectedPassengerIds={selectedPassengerIds}
          onTogglePassenger={handleTogglePassenger}
          onProceedToReview={handleConfirmPassengers}
          onBackToAvailability={() => setStep("AVAILABILITY")}
          isLoading={loadingAction === "passengers"}
        />
      )}

      {!loadingAction && (step === "REVIEW" || step === "CONFIRMATION" || step === "HANDOFF") && (
        <BookingReview
          step={step}
          train={selectedTrain}
          availability={availability}
          passengers={passengers}
          selectedPassengerIds={selectedPassengerIds}
          bookingContext={bookingContext}
          missingFields={missingFields}
          onPrepareBooking={handlePrepareBooking}
          onConfirmHandoff={handleConfirmHandoff}
          onBackToPassengers={() => setStep("PASSENGERS")}
          onReset={handleReset}
          isLoading={loadingAction === "preparing" || loadingAction === "handoff"}
        />
      )}

      {/* 5. Memory Preferences Modal */}
      <PreferencesModal
        isOpen={isPreferencesOpen}
        onClose={() => setIsPreferencesOpen(false)}
        toolService={toolService}
        userId={userId}
      />
    </AppShell>
  );
};

export default App;
