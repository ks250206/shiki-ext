import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'
import movedRoutes from './matlib-routes.json' with { type: 'json' }
import shiki from './src/grammar.mjs'

export default defineConfig({
  site: 'https://ks250206.github.io',
  base: process.env.SHIKI_BASE || '/',
  // Preserve inbound links to the materials documentation, which moved out as matlib and is now zairyo.
  redirects: Object.fromEntries(['', 'en/'].flatMap(locale =>
    movedRoutes.map(route => [`/${locale}${route}/`, `https://ks250206.github.io/zairyo/${locale}${route.replace('reference/matlib', 'reference/zairyo')}/`])
  )),
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Shiki Ext',
      defaultLocale: 'root',
      routeMiddleware: './src/route-middleware.ts',
      components: { LanguageSelect: './src/LanguageSelect.astro' },
      locales: {
        root: { label: '日本語', lang: 'ja' },
        en: { label: 'English', lang: 'en' },
      },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/ks250206/shiki-ext' }],
      customCss: ['./src/styles/theme.css'],
      expressiveCode: { shiki: { langs: [shiki] } },
      sidebar: [
        { label: '使い方', translations: { en: 'Guide' },
          items: ['guide/start', 'guide/tune', 'guide/plot', 'guide/parse', 'guide/observe', 'guide/state', 'guide/flow', 'guide/lab', 'guide/book', 'guide/native', 'guide/compat'] },
        { label: 'API リファレンス', translations: { en: 'API reference' },
          items: [
            { label: 'tune', collapsed: true, items: [{ autogenerate: { directory: 'reference/tune', collapsed: true } }] },
            { label: 'plot', collapsed: true, items: [{ autogenerate: { directory: 'reference/plot', collapsed: true } }] },
            { label: 'parse', collapsed: true, items: [{ autogenerate: { directory: 'reference/parse', collapsed: true } }] },
            { label: 'observe', collapsed: true, items: [{ autogenerate: { directory: 'reference/observe', collapsed: true } }] },
            { label: 'observe_michi', collapsed: true, items: [{ autogenerate: { directory: 'reference/observe_michi', collapsed: true } }] },
            { label: 'state', collapsed: true, items: [{ autogenerate: { directory: 'reference/state', collapsed: true } }] },
            { label: 'flow', collapsed: true, items: [{ autogenerate: { directory: 'reference/flow', collapsed: true } }] },
            { label: 'lab', collapsed: true, items: [{ autogenerate: { directory: 'reference/lab', collapsed: true } }] },
            { label: 'book', collapsed: true, items: [{ autogenerate: { directory: 'reference/book', collapsed: true } }] },
            { label: 'native', collapsed: true, items: [{ autogenerate: { directory: 'reference/native', collapsed: true } }] },
          ] },
      ],
    }),
  ],
})
