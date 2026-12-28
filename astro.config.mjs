import { defineConfig } from "astro/config";
import mdx from "@astrojs/mdx";
import sitemap from "@astrojs/sitemap";
import tailwind from "@astrojs/tailwind";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import remarkReadingTime from "./src/lib/remark-reading-time.ts";

// URLs from the previous version of the site, still known to search engines.
const oldPublications = [
  "2024-asonam-culture",
  "2024-courb-culture",
  "2024-courb-inets",
  "2024-webmedia",
  "2025-asonam-cityhood",
  "2025-jisa-culture",
  "2025-jisa-inets",
];

export default defineConfig({
  site: "https://gustavohsantos.com",
  integrations: [mdx(), sitemap(), tailwind()],
  redirects: {
    "/publications": "/papers/",
    "/publications/2025-kdd-umc": "/papers/2025-kdd-umc/",
    ...Object.fromEntries(oldPublications.map((slug) => [`/publications/${slug}`, "/papers/"])),
    "/news": "/",
    "/work": "/",
    "/projects/cityhood": "/projects/",
    "/projects/h3-cities": "/projects/",
  },
  markdown: {
    remarkPlugins: [remarkMath, [remarkReadingTime, { wordsPerMinute: 200 }]],
    rehypePlugins: [rehypeKatex],
    shikiConfig: { wrap: true },
  },
});
