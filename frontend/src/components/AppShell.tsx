"use client";

import {
  Activity,
  ArrowUpRight,
  Bot,
  ChevronDown,
  Command,
  Files,
  GitCompareArrows,
  LayoutDashboard,
  Menu,
  ShieldAlert,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

type AppShellProps = {
  children: React.ReactNode;
  projectId?: string;
  projectName?: string;
  title: string;
  eyebrow?: string;
  actions?: React.ReactNode;
};

export function AppShell({
  children,
  projectId,
  projectName,
  title,
  eyebrow = "Engineering Copilot",
  actions,
}: AppShellProps) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const projectPath = projectId ? `/projects/${projectId}` : null;
  const links = [
    { href: "/", label: "Visão geral", icon: LayoutDashboard, active: pathname === "/" },
    ...(projectPath
      ? [
          {
            href: projectPath,
            label: "Documentos",
            icon: Files,
            active:
              pathname === projectPath ||
              pathname.startsWith(`${projectPath}/documents`),
          },
          {
            href: `${projectPath}/chat`,
            label: "Assistente IA",
            icon: Bot,
            active: pathname === `${projectPath}/chat`,
          },
          {
            href: `${projectPath}/compare`,
            label: "Comparar revisões",
            icon: GitCompareArrows,
            active: pathname === `${projectPath}/compare`,
          },
        ]
      : []),
  ];

  return (
    <div className="app-frame">
      {mobileOpen && (
        <button
          aria-label="Fechar menu"
          className="mobile-backdrop"
          onClick={() => setMobileOpen(false)}
        />
      )}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand-lockup">
          <div className="brand-mark">+NR</div>
          <div className="brand-copy">
            <strong>Engineering</strong>
            <span>Copilot workspace</span>
          </div>
          <button
            aria-label="Fechar navegação"
            className="icon-button sidebar-close"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        {projectPath ? (
          <Link className="workspace-switcher" href="/">
            <span className="workspace-avatar">{projectName?.slice(0, 1) ?? "P"}</span>
            <span className="workspace-name">
              <small>PROJETO ATUAL</small>
              <strong>{projectName ?? "Projeto"}</strong>
            </span>
            <ChevronDown aria-hidden="true" size={16} />
          </Link>
        ) : (
          <div className="workspace-switcher workspace-switcher-static">
            <span className="workspace-avatar workspace-avatar-global">
              <Command aria-hidden="true" size={17} />
            </span>
            <span className="workspace-name">
              <small>AMBIENTE</small>
              <strong>Espaço local</strong>
            </span>
            <Activity aria-hidden="true" className="online-indicator" size={16} />
          </div>
        )}

        <div className="nav-section-label">Workspace</div>
        <nav aria-label="Navegação principal" className="main-nav">
          {links.map(({ href, label, icon: Icon, active }) => (
            <Link
              aria-current={active ? "page" : undefined}
              className={`nav-link ${active ? "nav-link-active" : ""}`}
              href={href}
              key={href}
              onClick={() => setMobileOpen(false)}
            >
              <Icon aria-hidden="true" size={18} strokeWidth={1.8} />
              <span>{label}</span>
              {label === "Assistente IA" && <span className="nav-live-dot" />}
            </Link>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="security-note">
            <ShieldAlert aria-hidden="true" size={17} />
            <div>
              <strong>Ambiente local</strong>
              <p>API sem autenticação. Não exponha dados confidenciais.</p>
            </div>
          </div>
          <div className="profile-row">
            <div className="profile-avatar">NR</div>
            <div className="profile-copy">
              <strong>Equipe de engenharia</strong>
              <span>Workspace local</span>
            </div>
            <ArrowUpRight aria-hidden="true" size={16} />
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-heading">
            <button
              aria-label="Abrir navegação"
              className="icon-button mobile-menu-button"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={19} />
            </button>
            <div>
              <div className="breadcrumb">
                <span>{eyebrow}</span>
                <span className="breadcrumb-divider">/</span>
                <span className="breadcrumb-current">{title}</span>
              </div>
              <div className="topbar-title">{title}</div>
            </div>
          </div>
          <div className="topbar-actions">
            {actions}
            <div className="local-pill">
              <span />
              Local
            </div>
          </div>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
