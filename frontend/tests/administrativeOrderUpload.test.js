import { afterEach, describe, expect, it } from 'vitest'
import MockAdapter from 'axios-mock-adapter'
import client from '../src/api/client'
import { administrativeOrdersApi } from '../src/api'

const mock = new MockAdapter(client)

afterEach(() => {
  mock.reset()
})

describe('administrative order multipart uploads', () => {
  it.each([
    ['employee', (id, data, file) => administrativeOrdersApi.uploadEmployee(id, data, file),
      '/administrative-orders/employees/user-1'],
    ['organization', (id, data, file) => administrativeOrdersApi.uploadOrganization(id, data, file),
      '/administrative-orders/organizations/org-1'],
  ])('sends %s archive uploads as FormData', async (_scope, upload, endpoint) => {
    mock.onPost(endpoint).reply((config) => {
      expect(config.data).toBeInstanceOf(FormData)
      expect(config.data.get('order_number')).toBe('ORDER/2026')
      expect(config.data.get('issuing_authority')).toBe('دائرة صحة بابل')
      expect(config.data.get('file')).toBeInstanceOf(File)
      expect(config.headers['Content-Type']).toMatch(/multipart\/form-data/i)
      return [201, { success: true, data: { id: 'document-1' } }]
    })

    const file = new File(['%PDF-1.4'], 'order.pdf', { type: 'application/pdf' })
    const response = await upload(
      endpoint.includes('/employees/') ? 'user-1' : 'org-1',
      {
        order_number: 'ORDER/2026',
        issuing_authority: 'دائرة صحة بابل',
        notes: '',
      },
      file,
    )

    expect(response.data.id).toBe('document-1')
  })
})
