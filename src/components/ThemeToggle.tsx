"use client";

import { useEffect, useSyncExternalStore } from "react";
import { getExtra } from "@/i18n/extra";
import { THEME_KEY as KEY, type ThemePref } from "@/lib/theme";
import { useI18n } from "./I18nProvider";
import { Icon } from "./ui";

export type { ThemePref };
const ORDER: ThemePref[] = ["system", "light", "dark"];
const EVENT = "q-theme-change";

function resolve(pref: ThemePref): "light" | "dark" {
  if (pref !== "system") return pref;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyTheme(pref: ThemePref) {
  const d = document.documentElement;
  const r = resolve(pref);
  d.setAttribute("data-theme", r);
  d.setAttribute("data-theme-pref", pref);
  d.style.colorScheme = r;
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  return () => window.removeEventListener(EVENT, cb);
}

const readPref = (): ThemePref => (document.documentElement.getAttribute("data-theme-pref") as ThemePref) || "system";

/** Resolved theme of the page ("light" | "dark"); "light" during server render. */
export function useResolvedTheme(): "light" | "dark" {
  return useSyncExternalStore(
    subscribe,
    () => (document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light"),
    () => "light",
  );
}

export function ThemeToggle() {
  const { locale } = useI18n();
  const x = getExtra(locale).theme;
  const pref = useSyncExternalStore(subscribe, readPref, () => "system" as ThemePref);

  // While following the device, follow its changes too.
  useEffect(() => {
    if (pref !== "system") return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => applyTheme("system");
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, [pref]);

  const next = ORDER[(ORDER.indexOf(pref) + 1) % ORDER.length];
  const names: Record<ThemePref, string> = { system: x.system, light: x.light, dark: x.dark };
  const icon = pref === "dark" ? "moon" : pref === "light" ? "sun" : "monitor";
  return (
    <button
      type="button"
      className="q-btn q-btn-ghost q-btn-sm px-2.5 text-ink-2 hover:text-ink"
      title={`${x.label}: ${names[pref]}`}
      aria-label={`${x.label}: ${names[pref]}. → ${names[next]}`}
      onClick={() => {
        try {
          localStorage.setItem(KEY, next);
        } catch {
          /* storage unavailable: the choice lasts for this page only */
        }
        applyTheme(next);
      }}
    >
      <Icon name={icon} size={20} />
    </button>
  );
}
