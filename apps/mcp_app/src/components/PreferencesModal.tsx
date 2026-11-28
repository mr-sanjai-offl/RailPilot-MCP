import React, { useEffect, useState } from "react";
import { UserMemory } from "../mcp/types";
import { McpToolService } from "../mcp/tools";

export interface PreferencesModalProps {
  isOpen: boolean;
  onClose: () => void;
  toolService: McpToolService;
  userId: string;
}

export const PreferencesModal: React.FC<PreferencesModalProps> = ({
  isOpen,
  onClose,
  toolService,
  userId,
}) => {
  const [memories, setMemories] = useState<UserMemory[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [newKey, setNewKey] = useState("");
  const [newValue, setNewValue] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchMemories = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await toolService.getMemories(userId);
      if (res.status === "ok") {
        setMemories(res.data.memories || []);
      } else if (res.status === "error") {
        setError(res.error.message);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load preferences");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchMemories();
    }
  }, [isOpen, userId]);

  if (!isOpen) return null;

  const handleForget = async (key: string) => {
    try {
      const res = await toolService.forgetMemory({ user_id: userId, key });
      if (res.status === "ok") {
        setMemories((prev) => prev.filter((m) => m.key !== key));
      }
    } catch {
      // Ignore network errors in cleanup
    }
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKey.trim() || !newValue.trim()) return;
    setIsSubmitting(true);
    try {
      const res = await toolService.rememberPreference({
        user_id: userId,
        key: newKey.trim(),
        value: newValue.trim(),
        memory_type: "TRAVEL_PREFERENCE",
      });
      if (res.status === "ok") {
        setNewKey("");
        setNewValue("");
        await fetchMemories();
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to remember preference");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="preferences-title">
      <div className="modal-card">
        <div className="modal-header">
          <h2 id="preferences-title" className="modal-title">
            🧠 User Travel Preferences
          </h2>
          <button
            type="button"
            className="btn-icon"
            onClick={onClose}
            aria-label="Close preferences modal"
          >
            ✕
          </button>
        </div>

        <div className="modal-body">
          <p className="modal-desc">
            RailPilot remembers preferences like preferred berths, classes, and stations to speed up your booking queries while preserving token efficiency.
          </p>

          {error && <div className="alert alert-error">{error}</div>}

          {loading ? (
            <div className="loading-state">Loading preferences...</div>
          ) : memories.length === 0 ? (
            <div className="empty-state-card">
              <p className="empty-text">No preferences saved yet. Add your preferred travel class or stations below.</p>
            </div>
          ) : (
            <div className="memory-list" role="list">
              {memories.map((m) => (
                <div key={m.id || m.key} className="memory-item" role="listitem">
                  <div className="memory-info">
                    <span className="memory-key">{m.key}</span>
                    <span className="memory-val">{m.value}</span>
                    <span className="memory-type-badge">{m.memory_type}</span>
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => handleForget(m.key)}
                    aria-label={`Forget ${m.key}`}
                  >
                    Forget
                  </button>
                </div>
              ))}
            </div>
          )}

          <form onSubmit={handleAdd} className="preference-form">
            <h3 className="section-title">Add / Update Preference</h3>
            <div className="form-row">
              <input
                type="text"
                placeholder="Key (e.g. preferred_class)"
                value={newKey}
                onChange={(e) => setNewKey(e.target.value)}
                className="input-text"
                aria-label="Preference key"
                required
              />
              <input
                type="text"
                placeholder="Value (e.g. 3A)"
                value={newValue}
                onChange={(e) => setNewValue(e.target.value)}
                className="input-text"
                aria-label="Preference value"
                required
              />
            </div>
            <div className="form-actions">
              <button
                type="submit"
                disabled={isSubmitting || !newKey.trim() || !newValue.trim()}
                className="btn btn-primary btn-sm"
              >
                {isSubmitting ? "Saving..." : "Save Preference"}
              </button>
            </div>
          </form>
        </div>

        <div className="modal-footer">
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
