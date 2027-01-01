// Post-release builds. Keep the original 2.0.1 snapshot and its totals intact.
export const sourceReport = '2.0.1-source'
export const sourcePage = 'compatibility.reports.mc121'
export const sourceDate = '2027-01-02'

const fabric11 = {
  jar: 'ChatImage-2.0.1+1.21.11+fabric.jar',
  sha: 'f24fcccf5cc7233f576a4fc5616098b428a17146911f4b40c0ac6e2666e8f1c9',
}
const neo7 = {
  jar: 'ChatImage-2.0.1+1.21.7+neoforge.jar',
  sha: '49955ee5c688bbec1a7dd108de253aa66fe12cd104745c56a542d6607c3f48f0',
}
const neo9 = {
  jar: 'ChatImage-2.0.1+1.21.9+neoforge.jar',
  sha: 'c93f280e46fe873f35ce193686e7bd03032ac11b129aae093a2e22558bdf1790',
}
const neo11 = {
  jar: 'ChatImage-2.0.1+1.21.11+neoforge.jar',
  sha: '0a9e1b3aa8e90fb8dc2fa19e92ca51fd09a276d318880c170435e85501e6f21c',
}

function environment(id, mc, loaderVersion, file, modes) {
  const loader = file === fabric11 ? 'Fabric' : 'NeoForge'
  return modes.map(mode => {
    const server = mode === 'transfer'
    const checks = server ? ['S01', 'N01', 'N02', 'N03', 'N04', 'N05'] : ['boot', 'world', 'chat', 'media', 'gif', 'commands']
    if (!server && mc === '1.21.11') checks.push('confirm')
    return {
      id: id + '.' + mode, mc, loader, loaderVersion, java: 21, date: sourceDate,
      play: server ? 'mod' : 'solo', group: server ? 'source-server' : 'source-solo',
      mode, checks, files: [file], status: 'pass', sourceBuild: true, modVersion: '2.0.1',
      note: {
        zh: '2.0.1 发布后的源码构建。请核对补传文件与实测文件的摘要。' + (mode === 'with-api' ? '另装 Fabric API 0.141.7+1.21.11。' : ''),
        en: 'Built from source after the 2.0.1 release. Compare the download digest with the tested JAR below.' +
          (mode === 'with-api' ? ' Tested with Fabric API 0.141.7+1.21.11 installed separately.' : ''),
      },
    }
  })
}

export const sourceBuilds = [
  ...environment('F11a', '1.21.11', '0.17.3', fabric11, ['minimal']),
  ...environment('F11b', '1.21.11', '0.18.1', fabric11, ['minimal']),
  ...environment('F11c', '1.21.11', '0.20.1', fabric11, ['minimal', 'with-api', 'transfer']),
  ...environment('N07a', '1.21.7', '21.7.0-beta', neo7, ['minimal']),
  ...environment('N07b', '1.21.7', '21.7.1-beta', neo7, ['minimal']),
  ...environment('N07c', '1.21.7', '21.7.25-beta', neo7, ['minimal', 'transfer']),
  ...environment('N08', '1.21.8', '21.8.57', neo7, ['minimal', 'transfer']),
  ...environment('N09', '1.21.9', '21.9.16-beta', neo9, ['minimal', 'transfer']),
  ...environment('N10', '1.21.10', '21.10.64', neo9, ['minimal', 'transfer']),
  ...environment('N11', '1.21.11', '21.11.48', neo11, ['minimal', 'transfer']),
]
