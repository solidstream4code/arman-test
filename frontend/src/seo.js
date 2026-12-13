// Lightweight client-side meta management for the SPA. Updates the document
// title, description, canonical and Open Graph tags per page. Google renders
// JS and picks these up; static fallbacks live in index.html.

const SITE = "https://arman.com.ng";

const DEFAULT_TITLE =
  "Arman Wellness Enterprise — Skincare, Supplements & Wellness in Minna";
const DEFAULT_DESCRIPTION =
  "Arman Wellness Enterprise — authentic skincare, supplements and wellness products in Minna, Niger State. Shop online with free in-store pickup or nationwide delivery.";

function upsertMeta(attr, key, content) {
  if (!content) return;
  let el = document.head.querySelector(`meta[${attr}="${key}"]`);
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute("content", content);
}

function setCanonical(url) {
  let el = document.head.querySelector('link[rel="canonical"]');
  if (!el) {
    el = document.createElement("link");
    el.setAttribute("rel", "canonical");
    document.head.appendChild(el);
  }
  el.setAttribute("href", url);
}

// Strip HTML and collapse whitespace for descriptions from rich-text content.
export function plainText(html, max = 160) {
  if (!html) return "";
  const text = html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
  return text.length > max ? text.slice(0, max - 1).trimEnd() + "…" : text;
}

export function setPageMeta({ title, description, path, image } = {}) {
  const t = title ? `${title} — Arman Wellness Enterprise` : DEFAULT_TITLE;
  const d = description || DEFAULT_DESCRIPTION;
  const url = SITE + (path || window.location.pathname);

  document.title = t;
  upsertMeta("name", "description", d);
  upsertMeta("property", "og:title", t);
  upsertMeta("property", "og:description", d);
  upsertMeta("property", "og:url", url);
  upsertMeta("name", "twitter:title", t);
  upsertMeta("name", "twitter:description", d);
  if (image) {
    upsertMeta("property", "og:image", image);
    upsertMeta("name", "twitter:image", image);
  }
  setCanonical(url);
}

export { DEFAULT_TITLE, DEFAULT_DESCRIPTION };
