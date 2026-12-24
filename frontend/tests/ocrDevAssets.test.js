import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

describe('local OCR development asset setup', () => {
  it('prepares same-origin worker and WASM assets before starting Vite dev', async () => {
    const packageJson = JSON.parse(
      await readFile(resolve(process.cwd(), 'package.json'), 'utf8'),
    )
    expect(packageJson.scripts.predev).toBe('node scripts/copy-ocr-assets.mjs')
    expect(packageJson.scripts.prebuild).toBe('node scripts/copy-ocr-assets.mjs')
  })
})
