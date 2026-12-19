interface FeedbackProps {
  message: string;
  onRetry: () => void;
}

export function Feedback({ message, onRetry }: FeedbackProps) {
  return (
    <div className="feedback" role="alert">
      <span>{message}</span>
      <button type="button" onClick={onRetry}>
        Réessayer
      </button>
    </div>
  );
}
