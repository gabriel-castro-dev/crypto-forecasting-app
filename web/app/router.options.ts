import type { RouterConfig } from '@nuxt/schema'
import { legacyRoutes } from '~/utils/legacy-routes'

export default <RouterConfig>{
  routes: routes => [...legacyRoutes, ...routes],
}
