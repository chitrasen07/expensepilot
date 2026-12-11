"use client";

import { SunMoon } from "lucide-react";

export function ThemeToggle() {
  function toggle() {
    const next = !document.documentElement.classList.contains("dark");
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("theme", next ? "dark" : "light");
  }

  return (
    <button type="button" className="btn-secondary" onClick={toggle} aria-label="Switch color theme">
      <SunMoon size={16} strokeWidth={1.75} />
      <span className="ml-2">Theme</span>
    </button>
  );
}
