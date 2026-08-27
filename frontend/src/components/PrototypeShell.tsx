import type { ReactNode } from "react";
import { AppHeader } from "./AppHeader";
import { DisclaimerBanner } from "./DisclaimerBanner";
import { GenerationModeBanner } from "./GenerationModeBanner";
import { NavLink, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Icon } from "./Icon";

type PrototypeShellProps = {
  children: ReactNode;
};

export function PrototypeShell({ children }: PrototypeShellProps) {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const isEvaluation = pathname.startsWith("/experiments");
  const isSystem = pathname.startsWith("/system");
  return (
    <div className={user ? "app-layout" : "auth-layout"}>
      <a className="skip-link" href="#main-content">Skip to content</a>
      {user ? <aside className="sidebar">
        <NavLink className="brand" to="/records"><span className="brand-symbol"><Icon name="logo" size={29} /></span><span>MediSummarize AI</span></NavLink>
        <nav aria-label="Workspace"><NavLink to="/records"><Icon name="records" />Records</NavLink><NavLink to="/system" className={isEvaluation ? "active" : undefined}><Icon name="activity" />System</NavLink></nav>
        <div className="sidebar-bottom"><div className="account"><span className="avatar">{user.email.charAt(0).toUpperCase()}</span><span className="account-email" title={user.email}>{user.email}</span><button className="icon-button" onClick={logout} aria-label="Sign out"><Icon name="logout" /></button></div></div>
      </aside> : <AppHeader />}
      <div className="app-body">{user && <header className="workspace-bar"><span className="breadcrumb"><NavLink to={isSystem || isEvaluation ? "/system" : "/records"}>{isSystem || isEvaluation ? "System" : "Records"}</NavLink>{isEvaluation && <><Icon name="arrow" size={14} /><span>Evaluation results</span></>}{/^\/records\/.+/.test(pathname) && <><Icon name="arrow" size={14} /><span>Record review</span></>}</span></header>}<GenerationModeBanner /><div id="main-content">{children}</div><DisclaimerBanner /></div>
    </div>
  );
}
