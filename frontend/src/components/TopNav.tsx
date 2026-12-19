import historyIcon from "../assets/history.svg";
import { Brand } from "./Brand";

interface TopNavProps {
  initials: string;
  onHome: () => void;
  onOpenHistory: () => void;
}

export function TopNav({ initials, onHome, onOpenHistory }: TopNavProps) {
  return (
    <header>
      <Brand onClick={onHome} />
      <button type="button" onClick={onOpenHistory}>
        <img src={historyIcon} alt="" />
        <span>Historique</span>
      </button>
      <b className="avatar" aria-hidden="true">
        {initials}
      </b>
    </header>
  );
}
