import { describe, expect, it } from 'vitest'
import { recognizeLocalImage } from './localOcr'

describe('device-local OCR input guards', () => {
  it('rejects non-image files before loading the OCR engine', async () => {
    const file = new Blob(['not an image'], { type: 'application/pdf' })
    await expect(recognizeLocalImage(file)).rejects.toThrow('اختر صورة واضحة')
  })

  it('rejects images larger than the local processing limit', async () => {
    const file = new Blob([new Uint8Array(10 * 1024 * 1024 + 1)], { type: 'image/png' })
    await expect(recognizeLocalImage(file)).rejects.toThrow('10 ميغابايت')
  })
})
