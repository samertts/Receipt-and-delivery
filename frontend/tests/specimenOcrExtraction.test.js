import { describe, expect, it } from 'vitest'
import { extractSpecimenSuggestions } from '../src/services/specimenOcrExtraction'

describe('deterministic specimen OCR field extraction', () => {
  it('maps labeled Arabic and English values to allowed specimen fields', () => {
    const extracted = extractSpecimenSuggestions([
      'المعرف المرجعي المحلي: LOCAL-REF-4B73D6F7-8029-4C5E-937B-0DE254FAC698',
      'رقم طلب الفحص: LAB-2026-001',
      'البرنامج: غربلة حديثي الولادة',
      'الأولوية: عاجلة',
      'وقت الجمع: 2026-12-24 10:45',
      'رمز جامع العينة: EMP-014',
      'نوع العينة: Blood',
      'المؤسسة الجامعة: مركز صحي الحلة',
    ].join('\n'), {
      specimenTypes: [{ id: 'type-1', code: 'BLD', name: 'Blood' }],
      organizations: [{ id: 'org-1', name: 'مركز صحي الحلة' }],
    })

    expect(extracted.values).toEqual({
      patient_ref: 'LOCAL-REF-4B73D6F7-8029-4C5E-937B-0DE254FAC698',
      order_ref: 'LAB-2026-001',
      program_code: 'NBS',
      priority: 'urgent',
      collected_at: '2026-12-24T10:45',
      collected_by: 'EMP-014',
      specimen_type_id: 'type-1',
      origin_organization_id: 'org-1',
    })
    expect(extracted.suggestions).toHaveLength(8)
  })

  it('parses Arabic digits and day-first collection dates', () => {
    const extracted = extractSpecimenSuggestions([
      'وقت الجمع: ٢٤/١٢/٢٠٢٦ ٠٨:٣٠',
      'البرنامج: PHC',
      'الأولوية: اعتيادية',
    ].join('\n'))
    expect(extracted.values).toEqual({
      program_code: 'PHC',
      priority: 'routine',
      collected_at: '2026-12-24T08:30',
    })
  })

  it('does not extract patient names, national IDs, or unlabeled identifiers', () => {
    const extracted = extractSpecimenSuggestions([
      'اسم المريض: مثال تجريبي',
      'الرقم الوطني: 123456789012',
      'رقم عشوائي: 12345',
    ].join('\n'))
    expect(extracted.values).toEqual({})
  })

  it('rejects direct identifiers and human-readable references', () => {
    for (const reference of [
      'SITE-123456789012',
      'LOCAL-JaneDoe1984',
      'NID-123456789012',
      'LOCAL-REF-0001',
    ]) {
      const extracted = extractSpecimenSuggestions(
        `المعرف المرجعي المحلي: ${reference}`,
      )
      expect(extracted.values).not.toHaveProperty('patient_ref')
    }
  })

  it('rejects malformed local references and invalid collection dates', () => {
    const extracted = extractSpecimenSuggestions([
      'المعرف المرجعي المحلي: 123456789',
      'وقت الجمع: 2026-19-45 29:88',
    ].join('\\n'))
    expect(extracted.values).toEqual({})
  })
})
