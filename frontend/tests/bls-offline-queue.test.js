import { beforeEach, describe, expect, it, vi } from 'vitest'
import { webcrypto } from 'node:crypto'

const databases = new Map()

class FakeTransaction {
  constructor(database, names) {
    this.database = database
    this.names = Array.isArray(names) ? names : [names]
    this.pending = 0
    this.aborted = false
    this.completionScheduled = false
  }

  objectStore(name) {
    if (!this.names.includes(name)) throw new Error(`Store not in transaction: ${name}`)
    const values = this.database.stores.get(name)
    if (!values) throw new Error(`Unknown object store: ${name}`)
    return new FakeObjectStore(this, name, values)
  }

  request(operation) {
    const request = {}
    this.pending += 1
    queueMicrotask(() => {
      if (this.aborted) {
        this.pending -= 1
        return
      }
      try {
        request.result = operation()
        request.onsuccess?.({ target: request })
      } catch (error) {
        request.error = error
        request.onerror?.({ target: request })
      } finally {
        this.pending -= 1
        this.scheduleComplete()
      }
    })
    return request
  }

  scheduleComplete() {
    if (this.pending || this.completionScheduled || this.aborted) return
    this.completionScheduled = true
    queueMicrotask(() => {
      this.completionScheduled = false
      if (!this.pending && !this.aborted) this.oncomplete?.()
    })
  }

  abort() {
    this.aborted = true
    queueMicrotask(() => this.onabort?.())
  }
}

class FakeObjectStore {
  constructor(transaction, name, values) {
    this.transaction = transaction
    this.name = name
    this.values = values
  }

  get(key) {
    return this.transaction.request(() => this.values.get(key))
  }

  put(value) {
    return this.transaction.request(() => {
      this.values.set(value.key, value)
      return value.key
    })
  }

  delete(key) {
    return this.transaction.request(() => this.values.delete(key))
  }

  count() {
    return this.transaction.request(() => this.values.size)
  }

  getAll() {
    return this.transaction.request(() => [...this.values.values()])
  }
}

class FakeDatabase {
  constructor(name) {
    this.name = name
    this.stores = new Map()
    this.objectStoreNames = {
      contains: storeName => this.stores.has(storeName),
    }
  }

  createObjectStore(name) {
    if (!this.stores.has(name)) this.stores.set(name, new Map())
  }

  transaction(names) {
    return new FakeTransaction(this, names)
  }

  close() {}
}

const fakeIndexedDB = {
  open(name) {
    const request = {}
    queueMicrotask(() => {
      let database = databases.get(name)
      const upgrade = !database
      if (!database) {
        database = new FakeDatabase(name)
        databases.set(name, database)
      }
      request.result = database
      if (upgrade) request.onupgradeneeded?.({ target: request })
      request.onsuccess?.({ target: request })
    })
    return request
  },
}

describe('BLS encrypted offline specimen queue', () => {
  let queue

  beforeEach(async () => {
    databases.clear()
    vi.stubGlobal('indexedDB', fakeIndexedDB)
    vi.stubGlobal('crypto', webcrypto)
    vi.resetModules()
    queue = await import('../src/offline/blsQueue.js')
  })

  it('encrypts and flushes a queued specimen exactly once', async () => {
    const specimen = {
      idempotency_key: 'offline-specimen-001',
      origin_organization_id: 'org-center-01',
      patient_ref: 'LOCAL-REF-001',
      specimen_type_id: 'type-blood-01',
    }
    await queue.enqueueSpecimen(specimen, 'user-01')

    expect(await queue.getPendingSpecimenCount('user-01')).toBe(1)

    const sent = []
    const result = await queue.flushSpecimenQueue(async payload => {
      sent.push(payload)
    }, 'user-01')

    expect(result).toEqual({ sent: 1, failed: 0 })
    expect(sent).toEqual([specimen])
    expect(await queue.getPendingSpecimenCount('user-01')).toBe(0)
  })

  it('never flushes another account’s queued specimen', async () => {
    const first = {
      idempotency_key: 'offline-user-a',
      origin_organization_id: 'org-a',
      patient_ref: 'LOCAL-A',
    }
    const second = {
      idempotency_key: 'offline-user-b',
      origin_organization_id: 'org-b',
      patient_ref: 'LOCAL-B',
    }
    await queue.enqueueSpecimen(first, 'user-a')
    await queue.enqueueSpecimen(second, 'user-b')

    const sent = []
    const result = await queue.flushSpecimenQueue(async payload => {
      sent.push(payload)
    }, 'user-a')

    expect(result).toEqual({ sent: 1, failed: 0 })
    expect(sent).toEqual([first])
    expect(await queue.getPendingSpecimenCount('user-a')).toBe(0)
    expect(await queue.getPendingSpecimenCount('user-b')).toBe(1)
  })

  it('retains pending records and stops when server authorization is revoked', async () => {
    await queue.enqueueSpecimen({
      idempotency_key: 'offline-revoked-user',
      origin_organization_id: 'org-a',
      patient_ref: 'LOCAL-REVOKED',
    }, 'user-revoked')

    const send = vi.fn(async () => {
      const error = new Error('Forbidden')
      error.response = { status: 403 }
      throw error
    })

    const result = await queue.flushSpecimenQueue(send, 'user-revoked')

    expect(result).toEqual({ sent: 0, failed: 1 })
    expect(send).toHaveBeenCalledTimes(1)
    expect(await queue.getPendingSpecimenCount('user-revoked')).toBe(1)
  })

  it('rejects queue entries without idempotency or authenticated owner', async () => {
    await expect(queue.enqueueSpecimen({ origin_organization_id: 'org-a' }, 'user-a'))
      .rejects.toThrow('مفتاح منع التكرار مطلوب')
    await expect(queue.enqueueSpecimen({ idempotency_key: 'missing-owner' }, ''))
      .rejects.toThrow('لا يمكن حفظ عينة محلياً دون هوية حساب موثقة')
  })
})
