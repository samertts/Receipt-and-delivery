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

const notices = []
for (const [packageName, packagePath] of [
  ['tesseract.js', join(root, 'node_modules', 'tesseract.js', 'LICENSE')],
  ['tesseract.js-core', join(coreSource, 'LICENSE')],
]) {
  try {
    notices.push(`--- ${packageName} ---\n${await readFile(packagePath, 'utf8')}`)
  } catch {
    notices.push(`--- ${packageName} ---\nSee the package license in npm registry metadata.`)
  }
}
await writeFile(join(publicOcr, 'THIRD_PARTY_NOTICES.txt'), notices.join('\n\n'))
console.log(`Prepared same-origin Tesseract assets: worker + ${coreFiles.length} core files`)
