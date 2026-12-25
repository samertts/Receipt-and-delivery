import { copyFile, mkdir, readdir, readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const root = process.cwd()
const publicOcr = join(root, 'public', 'ocr')
const coreOutput = join(publicOcr, 'tesseract-core')
const workerSource = join(root, 'node_modules', 'tesseract.js', 'dist', 'worker.min.js')
const coreSource = join(root, 'node_modules', 'tesseract.js-core')

await mkdir(coreOutput, { recursive: true })
await copyFile(workerSource, join(publicOcr, 'worker.min.js'))

const coreFiles = (await readdir(coreSource)).filter((name) =>
  /^tesseract-core.*\.(?:js|wasm)$/.test(name)
)
const requiredVariants = [
  'tesseract-core.wasm.js',
  'tesseract-core-simd.wasm.js',
  'tesseract-core-lstm.wasm.js',
  'tesseract-core-simd-lstm.wasm.js',
]
for (const name of requiredVariants) {
  if (!coreFiles.includes(name)) {
    throw new Error(`Missing required Tesseract core variant: ${name}`)
  }
}
for (const name of coreFiles) {
  await copyFile(join(coreSource, name), join(coreOutput, name))
}

async function readPackageNotice(packageName, packagePath) {
  let metadata
  try {
    metadata = JSON.parse(await readFile(join(packagePath, 'package.json'), 'utf8'))
  } catch {
    return null
  }

  let licenseText = ''
  for (const candidate of ['LICENSE', 'LICENSE.md', 'LICENSE.txt', 'COPYING']) {
    try {
      licenseText = await readFile(join(packagePath, candidate), 'utf8')
      break
    } catch {
      // Try the next conventional license filename.
    }
  }

  return {
    packageName: `${packageName}@${metadata.version || 'unknown'}`,
    license: typeof metadata.license === 'string' ? metadata.license : 'SEE-PACKAGE-METADATA',
    text: licenseText,
  }
}

const packagePaths = [
  ['tesseract.js', join(root, 'node_modules', 'tesseract.js')],
  ['tesseract.js-core', coreSource],
  ['@zxing/browser', join(root, 'node_modules', '@zxing', 'browser')],
  ['@zxing/library', join(root, 'node_modules', '@zxing', 'library')],
]
for (const name of await readdir(join(root, 'node_modules'))) {
  if (name.startsWith('workbox-')) {
    packagePaths.push([name, join(root, 'node_modules', name)])
  }
}

const packageNotices = (await Promise.all(
  packagePaths.map(([name, packagePath]) => readPackageNotice(name, packagePath)),
)).filter(Boolean)

const licenseGroups = new Map()
for (const notice of packageNotices) {
  const key = notice.text || `SPDX:${notice.license}`
  if (!licenseGroups.has(key)) {
    licenseGroups.set(key, { packages: [], license: notice.license, text: notice.text })
  }
  licenseGroups.get(key).packages.push(notice.packageName)
}

const allNotices = [...licenseGroups.values()].map((group) => [
  `--- ${group.packages.join(', ')} | ${group.license} ---`,
  group.text || 'No standalone license file was packaged; consult the SPDX license metadata and upstream repository.',
].join('\\n'))

const tesseractNotices = packageNotices
  .filter((notice) => notice.packageName.startsWith('tesseract.js'))
  .map((notice) => [
    `--- ${notice.packageName} | ${notice.license} ---`,
    notice.text || 'No standalone license file was packaged; consult the SPDX license metadata and upstream repository.',
  ].join('\\n'))

await writeFile(join(publicOcr, 'THIRD_PARTY_NOTICES.txt'), tesseractNotices.join('\\n\\n'))
await writeFile(join(root, 'public', 'THIRD_PARTY_NOTICES.txt'), allNotices.join('\\n\\n'))
console.log(`Prepared same-origin Tesseract assets: worker + ${coreFiles.length} core files`)
console.log(`Collected license notices for ${packageNotices.length} installed packages`)
