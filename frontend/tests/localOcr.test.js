import { describe, expect, it, vi } from 'vitest'
import { createProgressDispatcher, readImageDimensions, recognizeLocalImage } from '../src/services/localOcr'

function pngHeader(width, height) {
  const bytes = new Uint8Array(24)
  bytes.set([0x89, 0x50, 0x4e, 0x47], 0)
  const view = new DataView(bytes.buffer)
  view.setUint32(16, width)
  view.setUint32(20, height)
  return new Blob([bytes], { type: 'image/png' })
}

function jpegHeader(width, height) {
  const bytes = new Uint8Array(21)
  bytes.set([0xff, 0xd8, 0xff, 0xc0], 0)
  const view = new DataView(bytes.buffer)
  view.setUint16(4, 17)
  bytes[6] = 8
  view.setUint16(7, height)
  view.setUint16(9, width)
  return new Blob([bytes], { type: 'image/jpeg' })
}

function webpHeader(width, height) {
  const bytes = new Uint8Array(30)
  bytes.set([...('RIFF')].map((x) => x.charCodeAt(0)), 0)
  bytes.set([...('WEBP')].map((x) => x.charCodeAt(0)), 8)
  bytes.set([...('VP8X')].map((x) => x.charCodeAt(0)), 12)
  const writeU24 = (offset, value) => {
    bytes[offset] = value & 0xff
    bytes[offset + 1] = (value >> 8) & 0xff
    bytes[offset + 2] = (value >> 16) & 0xff
  }
  writeU24(24, width - 1)
  writeU24(27, height - 1)
  return new Blob([bytes], { type: 'image/webp' })
}

describe('device-local OCR progress dispatch', () => {
  it('routes progress to the currently mounted panel callback', () => {
    const dispatcher = createProgressDispatcher()
    const firstPanel = vi.fn()
    const secondPanel = vi.fn()

    dispatcher.setCallback(firstPanel)
    dispatcher.publish({ status: 'recognizing text', progress: 0.4 })
    expect(firstPanel).toHaveBeenCalledWith({
      status: 'recognizing text',
      progress: 0.4,
    })

    // Worker remains alive across route changes; the callback is rebound.
    dispatcher.setCallback(secondPanel)
    dispatcher.publish({ status: 'recognizing text', progress: 0.7 })
    expect(firstPanel).toHaveBeenCalledTimes(1)
    expect(secondPanel).toHaveBeenCalledWith({
      status: 'recognizing text',
      progress: 0.7,
    })

    dispatcher.setCallback(null)
    dispatcher.publish({ status: 'done', progress: 1 })
    expect(secondPanel).toHaveBeenCalledTimes(1)
  })
})

describe('device-local OCR input guards', () => {
  it('rejects non-image files before loading the OCR engine', async () => {
    const file = new Blob(['not an image'], { type: 'application/pdf' })
    await expect(recognizeLocalImage(file)).rejects.toThrow('JPEG أو PNG أو WebP')
  })

  it('rejects images larger than the local processing limit before bitmap decode', async () => {
    const file = pngHeader(6000, 6000)
    await expect(recognizeLocalImage(file)).rejects.toThrow('أبعاد الصورة كبيرة جداً')
  })

  it('reads PNG dimensions from the header without decoding pixels', async () => {
    await expect(readImageDimensions(pngHeader(1920, 1080))).resolves.toEqual({
      width: 1920,
      height: 1080,
    })
  })

  it('rejects zero-dimension images before bitmap creation', async () => {
    await expect(recognizeLocalImage(pngHeader(0, 0))).rejects.toThrow('أبعاد الصورة كبيرة جداً')
  })

  it('reads JPEG dimensions before pixel decode', async () => {
    await expect(readImageDimensions(jpegHeader(1920, 1080))).resolves.toEqual({
      width: 1920,
      height: 1080,
    })
  })

  it('reads WebP extended dimensions before pixel decode', async () => {
    await expect(readImageDimensions(webpHeader(1280, 720))).resolves.toEqual({
      width: 1280,
      height: 720,
    })
  })

  it('rejects malformed image headers', async () => {
    const file = new Blob([new Uint8Array(32)], { type: 'image/webp' })
    await expect(readImageDimensions(file)).rejects.toThrow('تعذر قراءة أبعاد الصورة')
  })

  it('rejects images larger than 10 MiB before decoding', async () => {
    const file = new Blob([new Uint8Array(10 * 1024 * 1024 + 1)], { type: 'image/png' })
    await expect(recognizeLocalImage(file)).rejects.toThrow('10 ميغابايت')
  })
})
