import { config } from './2.0.0/config.mjs'
import { compatibility } from './2.0.0/compatibility.mjs'
import { k16 } from './2.0.0/k16.mjs'

// Snapshot the release inputs here. A new document revision must not implicitly
// change the defaults or the build that an old test result describes.
export const datasets = {
  '2.0.0': { config, compatibility, k16 },
}
