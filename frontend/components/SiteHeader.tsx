import { useCallback, useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { getSiteSettings } from "../lib/api";
import { ThemeToggle } from "./ThemeToggle";

const DEFAULT_GITHUB_URL = "https://github.com/Kamal-kishor1";

const NAV = [
  { href: "/projects", label: "Projects" },
  { href: "/skills", label: "Skills" },
  { href: "/experience", label: "Experience" },
  { href: "/blog", label: "Writing" },
  { href: "/resume", label: "Résumé" },
  { href: "/contact", label: "Contact" },
];

function navClass(isActive: boolean) {
  return `rounded-sm transition-colors hover:text-[var(--color-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)] ${isActive ? "font-semibold text-[var(--color-accent)]" : ""}`;
}

export default function SiteHeader() {
  const [githubUrl, setGithubUrl] = useState<string | null>(DEFAULT_GITHUB_URL);
  const [linkedinUrl, setLinkedinUrl] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const headerRef = useRef<HTMLElement>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const location = useLocation();
  const previousPath = useRef(location.pathname);

  useEffect(() => {
    getSiteSettings()
      .then((settings) => { setGithubUrl(settings.github_url); setLinkedinUrl(settings.linkedin_url); })
      .catch(() => undefined);
  }, []);

  const closeMenu = useCallback((restoreFocus = true) => {
    setMenuOpen(false);
    if (restoreFocus) menuButtonRef.current?.focus();
  }, []);

  useEffect(() => {
    if (previousPath.current !== location.pathname) {
      previousPath.current = location.pathname;
      if (menuOpen) closeMenu();
    }
  }, [location.pathname, menuOpen, closeMenu]);

  useEffect(() => {
    if (!menuOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") closeMenu();
    };
    const onClickOutside = (event: MouseEvent) => {
      if (event.target instanceof Node && !headerRef.current?.contains(event.target)) closeMenu();
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("click", onClickOutside);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("click", onClickOutside);
    };
  }, [menuOpen, closeMenu]);

  const linkClicked = () => closeMenu();

  return (
    <header ref={headerRef} className="border-b border-[var(--color-border)]">
      <div className="mx-auto flex min-h-16 max-w-5xl items-center justify-between gap-0 px-2 py-2 min-[280px]:gap-1 min-[280px]:px-3 sm:gap-3 sm:px-6 lg:min-h-0 lg:flex-row lg:gap-4 lg:px-6 lg:py-5">
        <Link to="/" aria-label="Kamal Kishor home" className="shrink-0 font-mono text-base font-semibold tracking-tight sm:text-lg">
          <span className="hidden min-[280px]:inline">Kamal Kishor</span><span className="min-[280px]:hidden">KK</span>
        </Link>

        <div className="flex shrink-0 items-center gap-0 min-[280px]:gap-1 lg:hidden">
          <ThemeToggle className="!h-11 !w-11" />
          <NavLink to="/resume" className={({ isActive }) => `inline-flex min-h-11 items-center rounded-sm px-1 font-mono text-[0.6875rem] ${navClass(isActive)} min-[280px]:px-2 min-[280px]:text-xs sm:px-3 sm:text-sm`} onClick={linkClicked}>
            Résumé
          </NavLink>
          <button
            ref={menuButtonRef}
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-sm text-[var(--color-text-muted)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]"
            aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={menuOpen}
            aria-controls="mobile-primary-navigation"
            onClick={() => setMenuOpen((open) => !open)}
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              {menuOpen ? <path d="m6 6 12 12M18 6 6 18" /> : <path d="M4 6h16M4 12h16M4 18h16" />}
            </svg>
          </button>
        </div>

        <nav aria-label="Primary navigation" className="hidden items-center gap-x-4 font-mono text-sm text-[var(--color-text-muted)] lg:flex lg:gap-5">
          {NAV.map((item) => (
            <NavLink key={item.href} to={item.href} className={({ isActive }) => navClass(isActive)}>
              {item.label}
            </NavLink>
          ))}
          <ThemeToggle />
          {linkedinUrl && <a href={linkedinUrl} target="_blank" rel="noreferrer" className="rounded-sm text-[var(--color-text-muted)] transition-colors hover:text-[var(--color-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]">LinkedIn<span className="sr-only"> (opens in a new tab)</span></a>}
          {githubUrl && (
            <a href={githubUrl} target="_blank" rel="noreferrer" aria-label="GitHub profile" title="GitHub profile" className="inline-flex h-8 w-8 items-center justify-center rounded-full text-[var(--color-text-muted)] transition-colors hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]">
              <GitHubIcon />
            </a>
          )}
        </nav>
      </div>

      <nav id="mobile-primary-navigation" aria-label="Mobile primary navigation" hidden={!menuOpen} className="border-t border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3 sm:px-6 lg:hidden">
        <div className="mx-auto flex max-w-5xl flex-col font-mono text-sm text-[var(--color-text-muted)]">
          {NAV.filter((item) => item.href !== "/resume").map((item) => (
            <NavLink key={item.href} to={item.href} className={({ isActive }) => `flex min-h-11 items-center px-3 ${navClass(isActive)}`} onClick={linkClicked}>
              {item.label}
            </NavLink>
          ))}
          {linkedinUrl && <a href={linkedinUrl} target="_blank" rel="noreferrer" className="flex min-h-11 items-center px-3 text-[var(--color-text-muted)] transition-colors hover:text-[var(--color-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]" onClick={linkClicked}>LinkedIn<span className="sr-only"> (opens in a new tab)</span></a>}
          {githubUrl && <a href={githubUrl} target="_blank" rel="noreferrer" aria-label="GitHub profile" className="flex min-h-11 items-center gap-2 px-3 text-[var(--color-text-muted)] transition-colors hover:text-[var(--color-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent)]" onClick={linkClicked}><GitHubIcon />GitHub</a>}
        </div>
      </nav>
    </header>
  );
}

function GitHubIcon() {
  return <svg viewBox="0 0 24 24" className="h-[18px] w-[18px] fill-current" aria-hidden="true"><path d="M12 0C5.37 0 0 5.37 0 12c0 5.3 3.438 9.8 8.205 11.387.6.11.82-.26.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61-.546-1.387-1.333-1.756-1.333-1.756-1.09-.745.083-.729.083-.729 1.205.084 1.84 1.236 1.84 1.236 1.07 1.835 2.807 1.304 3.493.997.108-.775.418-1.305.762-1.605-2.665-.3-5.467-1.333-5.467-5.93 0-1.31.469-2.381 1.236-3.221-.124-.303-.536-1.524.117-3.176 0 0 1.008-.322 3.301 1.23a11.5 11.5 0 0 1 6.007 0c2.292-1.552 3.298-1.23 3.298-1.23.655 1.653.243 2.874.12 3.176.77.84 1.235 1.911 1.235 3.221 0 4.61-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .32.216.694.825.576C20.565 21.795 24 17.297 24 12 24 5.37 18.63 0 12 0Z" /></svg>;
}
