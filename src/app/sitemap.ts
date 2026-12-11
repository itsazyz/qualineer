import type { MetadataRoute } from "next";
import { locales } from "@/i18n/config";
import { tools } from "@/lib/catalog";
import { SITE_URL } from "@/lib/seo";

const PAGES = ["", "/start", "/tools", "/about", "/methodology", "/help", "/privacy", "/contact"];

export default function sitemap(): MetadataRoute.Sitemap {
  const paths = [...PAGES, ...tools.map((t) => `/tools/${t.slug}`)];
  return paths.map((path) => ({
    url: `${SITE_URL}/en${path}`,
    changeFrequency: "monthly",
    priority: path === "" ? 1 : path.startsWith("/tools/") ? 0.6 : 0.8,
    alternates: { languages: Object.fromEntries(locales.map((l) => [l, `${SITE_URL}/${l}${path}`])) },
  }));
}
