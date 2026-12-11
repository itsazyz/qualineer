"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { api } from "./api";
import type { ToolRecord } from "./types";

const noopSubscribe = () => () => {};

/** False during server render and hydration, true afterwards — gate reads of browser-only storage. */
export function useHydrated(): boolean {
  return useSyncExternalStore(noopSubscribe, () => true, () => false);
}

let healthCache: Promise<boolean> | null = null;

/** Whether the optional AI assistant is switched on for this deployment. */
export function useAiEnabled(): boolean {
  const [enabled, setEnabled] = useState(false);
  useEffect(() => {
    healthCache ??= api
      .health()
      .then((h) => h.ai_enabled)
      .catch(() => false);
    healthCache.then(setEnabled);
  }, []);
  return enabled;
}

const toolCache = new Map<string, Promise<ToolRecord>>();

export function loadTool(slug: string): Promise<ToolRecord> {
  if (!toolCache.has(slug)) {
    const p = fetch(`/api/tools/${slug}`).then((r) => {
      if (!r.ok) throw new Error("tool");
      return r.json() as Promise<ToolRecord>;
    });
    p.catch(() => toolCache.delete(slug));
    toolCache.set(slug, p);
  }
  return toolCache.get(slug)!;
}

/** localStorage helpers that never throw (private mode, quota, disabled storage). */
export const store = {
  get<T>(key: string): T | null {
    try {
      const raw = localStorage.getItem(key);
      return raw ? (JSON.parse(raw) as T) : null;
    } catch {
      return null;
    }
  },
  set(key: string, value: unknown) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* quota exceeded or storage disabled: state stays in memory */
    }
  },
  remove(key: string) {
    try {
      localStorage.removeItem(key);
    } catch {
      /* ignore */
    }
  },
};
