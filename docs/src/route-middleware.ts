import { defineRouteMiddleware } from '@astrojs/starlight/route-data'

export const onRequest = defineRouteMiddleware(({ locals }) => {
  const route = locals.starlightRoute
  if (route.id !== '404') return

  // Pages serves a single 404.html at the requested URL, with no localized slug.
  route.head = route.head.filter(({ tag, attrs }) =>
    !(tag === 'link' && (attrs?.rel === 'canonical' || attrs?.rel === 'alternate')) &&
    !(tag === 'meta' && attrs?.property === 'og:url')
  )
})
