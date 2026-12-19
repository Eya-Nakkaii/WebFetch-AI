import { Dialog } from "./Dialog";
import type { HistoryEntry } from "../lib/types";

interface HistoryDialogProps {
  open: boolean;
  entries: HistoryEntry[];
  onClose: () => void;
  onSelect: (entry: HistoryEntry) => void;
}

export function HistoryDialog({ open, entries, onClose, onSelect }: HistoryDialogProps) {
  return (
    <Dialog open={open} title="Historique" onClose={onClose}>
      {entries.length === 0 ? (
        <p className="dialog-empty">Aucune recherche dans cette session.</p>
      ) : (
        <ul className="dialog-list">
          {entries.map((entry) => (
            <li key={entry.id}>
              <button
                type="button"
                onClick={() => {
                  onSelect(entry);
                  onClose();
                }}
              >
                {entry.question}
              </button>
            </li>
          ))}
        </ul>
      )}
    </Dialog>
  );
}
