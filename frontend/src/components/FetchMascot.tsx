import fetchPng from "../assets/fetch.png";

interface FetchMascotProps {
  bounce: boolean;
}

export function FetchMascot({ bounce }: FetchMascotProps) {
  return (
    <img
      className={`dog${bounce ? " dog--bounce" : ""}`}
      src={fetchPng}
      alt=""
      aria-hidden="true"
    />
  );
}
