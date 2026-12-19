import { forwardRef, useLayoutEffect, useState } from "react";

interface QuestionFieldProps {
  value: string;
  onChange: (value: string) => void;
  onSubmitShortcut: () => void;
}

// Long questions no longer fit the ruled-lines background cleanly at the
// full display size (62px): past two wrapped lines the text would overrun
// the lines or overlap them, so it drops to a smaller size and the lines
// are removed rather than mismatched.
const LONG_THRESHOLD_LINES = 2;

export const QuestionField = forwardRef<HTMLTextAreaElement, QuestionFieldProps>(
  function QuestionField({ value, onChange, onSubmitShortcut }, ref) {
    const [isLong, setIsLong] = useState(false);

    useLayoutEffect(() => {
      const node = typeof ref === "function" ? null : ref?.current;
      if (!node) return;
      node.style.height = "auto";
      const lineHeight = parseFloat(getComputedStyle(node).lineHeight || "0") || 1;
      const lines = lineHeight ? node.scrollHeight / lineHeight : 0;
      setIsLong(lines > LONG_THRESHOLD_LINES + 1);
      node.style.height = "";
    }, [value, ref]);

    return (
      <>
        <label htmlFor="question" style={{ position: "absolute", width: 1, height: 1, overflow: "hidden", clip: "rect(0 0 0 0)" }}>
          Ta question
        </label>
        <textarea
          id="question"
          ref={ref}
          className="question-field"
          style={isLong ? { background: "none" } : undefined}
          placeholder="Que cherches-tu ?"
          required
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
              event.preventDefault();
              onSubmitShortcut();
            }
          }}
        />
      </>
    );
  }
);
