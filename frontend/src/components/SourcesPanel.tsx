import type { WebSource } from "../lib/types";
import { isHttpUrl } from "../lib/citations";

interface SourcesPanelProps {
  sources: WebSource[];
}

export function SourcesPanel({ sources }: SourcesPanelProps) {
  if (sources.length === 0) {
    return null;
  }

  return (
    <div className="sources-panel">
      <details open>
        <summary>Sources ({sources.length})</summary>
        {sources.map((source, index) => {
          const label = `S${index + 1}`;
          return (
            <div className="source-item" id={`source-${label}`} key={source.url}>
              <span className="source-item__label">[{label}]</span>
              <span className="source-item__meta">
                {source.title}
                {" · "}
                {isHttpUrl(source.url) ? (
                  <a href={source.url} target="_blank" rel="noreferrer noopener">
                    {source.url}
                  </a>
                ) : (
                  source.url
                )}
              </span>
              <div className="source-item__content">{source.content}</div>
            </div>
          );
        })}
      </details>
    </div>
  );
}
