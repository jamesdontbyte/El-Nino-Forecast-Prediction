import { useState } from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";

const sections = [
  { id: "summary", label: "Summary" },
  { id: "forecast", label: "Forecast" },
  { id: "risk", label: "Risk" },
  { id: "impact", label: "Impact" },
  { id: "simulation", label: "Simulation" },
] as const;

// Sticky bar with in-page links. Smooth scrolling is set in index.css, behind the reduced-motion guard.
function TopBar() {
  // index.html sets the "dark" class before the first paint; read it back here.
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));

  const toggleTheme = () => {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    setDark(next);
    try {
      localStorage.setItem("theme", next ? "dark" : "light");
    } catch {
      // Storage can be blocked (private window); the theme then lasts only for this visit.
    }
  };

  // z-[1100]: above Leaflet, whose panes and controls go up to z-index 1000.
  return (
    <header className="sticky top-0 z-[1100] border-b bg-background/90 backdrop-blur">
      {/* On a phone the links get their own row under the title; from sm up, one row. */}
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 sm:py-3">
        <h1 className="min-w-0 flex-1 text-sm font-semibold sm:flex-none sm:text-base">El Niño Impact on Philippine Agriculture</h1>
        {/* Scrolls sideways on its own if it is still too wide, so the page itself never scrolls sideways. */}
        <nav aria-label="Sections" className="order-last flex w-full min-w-0 gap-1 overflow-x-auto [scrollbar-width:none] sm:order-none sm:ml-auto sm:w-auto">
          {sections.map((section) => (
            <a
              key={section.id}
              href={`#${section.id}`}
              className="shrink-0 rounded-full px-3 py-1 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              {section.label}
            </a>
          ))}
        </nav>
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
        >
          {dark ? <Sun /> : <Moon />}
        </Button>
      </div>
    </header>
  );
}

export default TopBar;
