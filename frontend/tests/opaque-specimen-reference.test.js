import { describe, expect, it } from 'vitest'
import { createOpaqueSpecimenReference } from '../src/utils/opaqueSpecimenReference'

describe('opaque specimen references', () => {
  it('creates a UUIDv4 reference using the secure random provider', () => {
    const provider = {
      getRandomValues(bytes) {
        bytes.fill(0x2a)
        return bytes
      },
    }

    const reference = createOpaqueSpecimenReference(provider)
    expect(reference).toMatch(/^LOCAL-REF-[0-9A-F]{8}-[0-9A-F]{4}-4[0-9A-F]{3}-[89AB][0-9A-F]{3}-[0-9A-F]{12}$/)
  })

  it('fails closed when secure random generation is unavailable', () => {
    expect(createOpaqueSpecimenReference({})).toBe('')
  })
})
