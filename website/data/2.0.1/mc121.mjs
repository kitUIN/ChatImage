// Verified Fabric 1.21.11 and NeoForge 1.21.7–1.21.11 results for ChatImage 2.0.1.
const date = '2027-01-02'

const fabric11 = {
  jar: 'ChatImage-2.0.1+1.21.11+fabric.jar',
  sha: 'f24fcccf5cc7233f576a4fc5616098b428a17146911f4b40c0ac6e2666e8f1c9',
}
const fabric11Release = {
  jar: 'ChatImage-2.0.1+1.21.11+fabric.jar',
  sha: '224b023182c447fe72f2cbaa51aa486114118964340b76ceb672021b0da0f0a9',
}
const neo7 = {
  jar: 'ChatImage-2.0.1+1.21.7+neoforge.jar',
  sha: '49955ee5c688bbec1a7dd108de253aa66fe12cd104745c56a542d6607c3f48f0',
}
const neo7Release = {
  jar: 'ChatImage-2.0.1+1.21.7+neoforge.jar',
  sha: '471c3e28d55a359a1816d14ca6f2382ce57e119acafd78990b22ee8ff68c838b',
}
const neo9 = {
  jar: 'ChatImage-2.0.1+1.21.9+neoforge.jar',
  sha: 'c93f280e46fe873f35ce193686e7bd03032ac11b129aae093a2e22558bdf1790',
}
const neo9Release = {
  jar: 'ChatImage-2.0.1+1.21.9+neoforge.jar',
  sha: '821c05d4b66e510e61a382fa084e0482141a4c5292a8dbbf4078791fcf9301bc',
}
const neo11 = {
  jar: 'ChatImage-2.0.1+1.21.11+neoforge.jar',
  sha: '0a9e1b3aa8e90fb8dc2fa19e92ca51fd09a276d318880c170435e85501e6f21c',
}
const neo11Release = {
  jar: 'ChatImage-2.0.1+1.21.11+neoforge.jar',
  sha: '767ddfee8324d0c29a4042e13877b4384880f5e4fd3dfba23e9d9b7322c1c077',
}

function environment(id, mc, loader, loaderVersion, modes) {
  return modes.map(([mode, file]) => {
    const server = mode === 'transfer'
    const checks = server ? ['S01', 'N01', 'N02', 'N03', 'N04', 'N05'] : ['boot', 'world', 'chat', 'media', 'gif', 'commands']
    return {
      id: id + '.' + mode,
      mc,
      loader,
      loaderVersion,
      java: 21,
      date,
      play: server ? 'mod' : 'solo',
      group: 'native',
      mode,
      checks,
      files: [file],
      status: 'pass',
      note: mode === 'with-api' ? {
        zh: '另装 Fabric API 0.141.7+1.21.11。',
        en: 'Tested with Fabric API 0.141.7+1.21.11 installed separately.',
      } : undefined,
    }
  })
}

export const mc121 = [
  ...environment('F11a', '1.21.11', 'Fabric', '0.17.3', [['minimal', fabric11]]),
  ...environment('F11b', '1.21.11', 'Fabric', '0.18.1', [['minimal', fabric11]]),
  ...environment('F11c', '1.21.11', 'Fabric', '0.20.1', [['minimal', fabric11Release], ['with-api', fabric11], ['transfer', fabric11]]),
  ...environment('N07a', '1.21.7', 'NeoForge', '21.7.0-beta', [['minimal', neo7]]),
  ...environment('N07b', '1.21.7', 'NeoForge', '21.7.1-beta', [['minimal', neo7]]),
  ...environment('N07c', '1.21.7', 'NeoForge', '21.7.25-beta', [['minimal', neo7Release], ['transfer', neo7]]),
  ...environment('N08', '1.21.8', 'NeoForge', '21.8.57', [['minimal', neo7Release], ['transfer', neo7]]),
  ...environment('N09', '1.21.9', 'NeoForge', '21.9.16-beta', [['minimal', neo9Release], ['transfer', neo9]]),
  ...environment('N10', '1.21.10', 'NeoForge', '21.10.64', [['minimal', neo9Release], ['transfer', neo9]]),
  ...environment('N11', '1.21.11', 'NeoForge', '21.11.48', [['minimal', neo11Release], ['transfer', neo11]]),
]
