# Web Vitals, Rendering Path & SEO Supplement

Distilled from OpenCode intake skills (`core-web-vitals`, `performance`, `seo`, `best-practices`, `web-quality-audit`) as a companion to `app-optimize`.

## 1. Core Web Vitals (Measure First)
- **LCP (Largest Contentful Paint <= 2.5s):** Identify the LCP element; preload hero media, eliminate render-blocking CSS/JS, optimize server TTFB, and serve properly sized modern image formats (`webp`/`avif`).
- **INP (Interaction to Next Paint <= 200ms):** Break up long main-thread tasks (>50ms), defer non-critical hydration/analytics, avoid layout thrashing on input handlers.
- **CLS (Cumulative Layout Shift <= 0.1):** Reserve explicit `width`/`height` or `aspect-ratio` on images/embeds, avoid injecting banners above existing content, use `font-display: swap` with fallback metrics.

## 2. Critical Rendering Path & Budgets
- Set an explicit starting performance budget for JS bundle size, total page weight, and request count.
- Inline critical CSS only when measured; defer non-critical scripts; compress text assets (Brotli/gzip) and set immutable cache headers on hashed static assets.

## 3. Technical SEO & Web Best Practices
- **Crawlability:** Ensure `robots.txt` blocks admin/private routes without blocking CSS/JS/static assets needed for rendering; provide canonical URLs and structured metadata.
- **Baseline Hygiene:** Valid HTML5 doctype, UTF-8 charset, responsive viewport meta tag, feature detection over UA sniffing, HTTPS everywhere, and no console errors.
