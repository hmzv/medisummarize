import { Link } from "react-router-dom";
import { Icon } from "./Icon";
export function AppHeader() {
  return <header className="public-header"><Link className="brand" to="/login"><span className="brand-symbol"><Icon name="logo" size={25} /></span><span>MediSummarize AI</span></Link></header>;
}
