import arrowIcon from "../assets/arrow.svg";

interface SearchButtonProps {
  loading: boolean;
}

export function SearchButton({ loading }: SearchButtonProps) {
  return (
    <button type="submit" className="go" disabled={loading}>
      {loading ? "Recherche en cours…" : "Rechercher"}
      <img src={arrowIcon} alt="" />
    </button>
  );
}
