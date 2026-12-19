import { useEffect, useRef, type ReactNode } from "react";
import closeIcon from "../assets/close.svg";

interface DialogProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}

export function Dialog({ open, title, onClose, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    if (open && !node.open) {
      node.showModal();
    } else if (!open && node.open) {
      node.close();
    }
  }, [open]);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    // The native <dialog> already closes on Escape and restores focus to
    // whatever triggered showModal(); this just keeps React state in sync
    // with that native close (Escape, or the close button below).
    const handleClose = () => onClose();
    node.addEventListener("close", handleClose);
    return () => node.removeEventListener("close", handleClose);
  }, [onClose]);

  return (
    <dialog ref={ref} aria-labelledby="dialog-title">
      <button type="button" className="dialog-close" aria-label="Fermer" onClick={() => ref.current?.close()}>
        <img src={closeIcon} alt="" />
      </button>
      <h2 id="dialog-title">{title}</h2>
      <section>{children}</section>
    </dialog>
  );
}
