interface BrandProps {
  onClick: () => void;
}

export function Brand({ onClick }: BrandProps) {
  return (
    <button type="button" className="brand-link" onClick={onClick}>
      <span className="brand">
        WebFetch<sup>AI</sup>
      </span>
    </button>
  );
}
