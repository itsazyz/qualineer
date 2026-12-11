"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

/**
 * Reveals `.q-reveal` elements as they scroll into view. Mounted once in the layout; it also picks up elements that
 * client components add later. Nothing is hidden unless the head script enabled motion (html.q-motion).
 */
export function MotionObserver() {
  const pathname = usePathname();
  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-motion-ready", "1");
    if (!root.classList.contains("q-motion") || !("IntersectionObserver" in window)) {
      document.querySelectorAll(".q-reveal").forEach((el) => el.classList.add("is-in"));
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            e.target.classList.add("is-in");
            io.unobserve(e.target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 },
    );
    const watch = (scope: ParentNode) => scope.querySelectorAll(".q-reveal:not(.is-in)").forEach((el) => io.observe(el));
    watch(document);
    const mo = new MutationObserver((records) => {
      for (const r of records) r.addedNodes.forEach((n) => n instanceof Element && (n.matches(".q-reveal:not(.is-in)") ? io.observe(n) : watch(n)));
    });
    mo.observe(document.body, { childList: true, subtree: true });
    return () => {
      io.disconnect();
      mo.disconnect();
    };
  }, [pathname]);
  return null;
}

/**
 * "How a case works": the track between the four step points fills as the section scrolls through the viewport,
 * and each point lights up when the fill reaches it. It follows the visitor's scrolling, so it also runs under
 * "reduce motion" (without easing).
 */
export function ProcessSteps({ steps }: { steps: { title: string; text: string }[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const trackRef = useRef<HTMLSpanElement>(null);
  const [active, setActive] = useState(-1);
  const [live, setLive] = useState(false);

  useEffect(() => {
    const list = ref.current;
    const track = trackRef.current;
    if (!list || !track) return;
    let frame = 0;

    const layout = () => {
      const nodes = list.querySelectorAll<HTMLElement>("[data-node]");
      if (nodes.length < 2) return;
      const box = list.getBoundingClientRect();
      const a = nodes[0].getBoundingClientRect();
      const b = nodes[nodes.length - 1].getBoundingClientRect();
      const horizontal = Math.abs(a.top - b.top) < 4;
      if (horizontal) {
        const x0 = Math.min(a.left, b.left) + a.width / 2 - box.left;
        const x1 = Math.max(a.left, b.left) + a.width / 2 - box.left;
        Object.assign(track.style, { left: `${x0}px`, width: `${x1 - x0}px`, top: `${a.top - box.top + a.height / 2 - 1}px`, height: "2px" });
        track.dataset.axis = "x";
        track.style.setProperty("--origin", a.left > b.left ? "right" : "left");
      } else {
        const y0 = a.top + a.height / 2 - box.top;
        const y1 = b.top + b.height / 2 - box.top;
        Object.assign(track.style, { top: `${y0}px`, height: `${y1 - y0}px`, left: `${a.left - box.left + a.width / 2 - 1}px`, width: "2px" });
        track.dataset.axis = "y";
      }
    };

    const update = () => {
      frame = 0;
      layout();
      const vh = window.innerHeight;
      const r = list.getBoundingClientRect();
      // Starts filling when the list enters the lower part of the screen, full when its end passes the middle.
      // Driven by the visitor's own scrolling, so it stays on under "reduce motion" (the CSS drops the easing there).
      const p = Math.min(1, Math.max(0, (vh * 0.82 - r.top) / (r.height + vh * 0.28)));
      list.style.setProperty("--p", p.toFixed(3));
      const n = steps.length;
      setActive(p <= 0.01 ? -1 : Math.min(n - 1, Math.floor(p * (n - 1) + 0.02)));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    frame = requestAnimationFrame(() => {
      setLive(true);
      update();
    });
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [steps.length]);

  return (
    <div ref={ref} className="relative mt-8" data-live={live}>
      <span ref={trackRef} className="q-track" aria-hidden="true">
        <span className="q-track-fill" />
      </span>
      <ol className="q-process grid gap-8 md:grid-cols-4 md:gap-6">
      {steps.map((s, i) => {
        const on = i <= active;
        return (
          <li key={s.title} className="ps-12 md:ps-0">
            <span
              data-node
              data-on={on}
              className="q-step-node absolute start-0 top-0 z-[1] flex h-8 w-8 items-center justify-center rounded-full border-2 border-accent bg-surface text-sm font-bold text-accent-strong tabular-nums md:relative"
            >
              {i + 1}
            </span>
            <div className="q-step-text" data-on={on}>
              <p className="font-semibold md:mt-4">{s.title}</p>
              <p className="mt-1 max-w-[34ch] text-[0.9375rem] text-ink-2">{s.text}</p>
            </div>
          </li>
        );
      })}
      </ol>
    </div>
  );
}
