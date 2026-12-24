function normalize(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
    .replace(/[أإآ]/g, 'ا')
    .replace(/ى/g, 'ي')
    .replace(/\s+/g, ' ')
    .trim();
}

function westernDigits(value) {
  return String(value).replace(/[٠-٩۰-۹]/g, (digit) => {
    const arabic = '٠١٢٣٤٥٦٧٨٩';
    const persian = '۰۱۲۳۴۵۶۷۸۹';
    const index = arabic.indexOf(digit);
    return String(index >= 0 ? index : persian.indexOf(digit));
  });
}

function labeledValue(text, labels) {
  const wanted = new Set(labels.map(normalize));
  const lines = String(text || '').split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
  for (const line of lines) {
    const separator = line.search(/[:：]/);
    if (separator >= 0) {
      const label = normalize(line.slice(0, separator));
      if (wanted.has(label)) {
        const value = line.slice(separator + 1).trim();
        if (value) return value;
      }
    }
    const normalizedLine = normalize(line);
    for (const label of wanted) {
      if (normalizedLine.startsWith(label + ' ')) {
        const value = line.slice(label.length).trim();
        if (value) return value;
      }
    }
  }
  return '';
}

function parseCollectionDate(value) {
  const text = westernDigits(value);
  let match = text.match(/(\d{4})[-/](\d{1,2})[-/](\d{1,2})[ T]+(\d{1,2}):(\d{2})/);
  let year, month, day, hour, minute;
  if (match) {
    [, year, month, day, hour, minute] = match;
  } else {
    match = text.match(/(\d{1,2})[/-](\d{1,2})[/-](\d{4})\s+(\d{1,2}):(\d{2})/);
    if (!match) return '';
    [, day, month, year, hour, minute] = match;
  }
  const parts = [year, month, day, hour, minute].map(Number);
  const [y, m, d, h, min] = parts;
  const check = new Date(Date.UTC(y, m - 1, d, h, min));
  if (check.getUTCFullYear() !== y || check.getUTCMonth() !== m - 1 ||
      check.getUTCDate() !== d || h > 23 || min > 59) return '';
  return [String(y).padStart(4, '0'), String(m).padStart(2, '0'), String(d).padStart(2, '0')].join('-') +
    'T' + String(h).padStart(2, '0') + ':' + String(min).padStart(2, '0');
}

export function extractSpecimenSuggestions(text, { specimenTypes = [], organizations = [] } = {}) {
  const values = {};
  const suggestions = [];
  const add = (key, label, value, confidence = 0.9, displayValue = value) => {
    if (!value) return;
    values[key] = value;
    suggestions.push({ key, label, value: displayValue, confidence });
  };

  const localRef = labeledValue(text, [
    'المعرف المرجعي المحلي', 'المرجع المحلي', 'local reference', 'local ref',
  ]);
  const opaqueLocalRef = westernDigits(localRef).toUpperCase();
  if (/^LOCAL-REF-[0-9A-F]{8}-[0-9A-F]{4}-4[0-9A-F]{3}-[89AB][0-9A-F]{3}-[0-9A-F]{12}$/.test(opaqueLocalRef)) {
    add('patient_ref', 'المعرف المرجعي المحلي', opaqueLocalRef, 0.96);
  }

  const orderRef = labeledValue(text, [
    'رقم طلب الفحص', 'رقم الطلب', 'مرجع الطلب', 'order reference', 'order number', 'order no',
  ]);
  if (/^[A-Za-z0-9][A-Za-z0-9._/-]{1,79}$/.test(orderRef)) {
    add('order_ref', 'رقم طلب الفحص', orderRef, 0.92);
  }

  const programRaw = labeledValue(text, ['البرنامج', 'رمز البرنامج', 'program', 'program code']);
  const programValue = normalize(programRaw);
  const programCode = /\bnbs\b|غربلة حديثي الولادة|فحص حديثي الولادة/.test(programValue) ? 'NBS'
    : /\bphc\b|الرعاية الاولية|مركز صحي/.test(programValue) ? 'PHC'
    : /\bcds\b|الترصد الوبائي|الترصد/.test(programValue) ? 'CDS' : '';
  if (programCode) add('program_code', 'البرنامج', programCode, 0.9);

  const priorityRaw = normalize(labeledValue(text, ['الأولوية', 'الاولوية', 'priority']));
  const priority = /حرج|critical/.test(priorityRaw) ? 'critical'
    : /عاجل|urgent/.test(priorityRaw) ? 'urgent'
    : /اعتيادي|روتيني|routine|normal/.test(priorityRaw) ? 'routine' : '';
  if (priority) add('priority', 'الأولوية', priority, 0.88);

  const collectionRaw = labeledValue(text, [
    'تاريخ ووقت الجمع', 'وقت الجمع', 'تاريخ الجمع', 'collected at', 'collection date',
  ]);
  const collectedAt = parseCollectionDate(collectionRaw);
  if (collectedAt) add('collected_at', 'وقت الجمع', collectedAt, 0.86);

  const collectorRaw = labeledValue(text, ['رمز جامع العينة', 'رمز الجامع', 'collector code', 'collected by']);
  if (/^[A-Za-z0-9][A-Za-z0-9._/-]{0,39}$/.test(collectorRaw)) {
    add('collected_by', 'رمز جامع العينة', collectorRaw, 0.88);
  }

  const typeRaw = labeledValue(text, ['نوع العينة', 'فئة العينة', 'specimen type']);
  if (typeRaw) {
    const match = specimenTypes.find((item) =>
      normalize(item.code) === normalize(typeRaw) || normalize(item.name) === normalize(typeRaw)
    );
    if (match) add('specimen_type_id', 'نوع العينة', match.id, 0.95, match.name || match.code);
  }

  const organizationRaw = labeledValue(text, [
    'المؤسسة الجامعة', 'المركز الصحي', 'جهة الجمع', 'origin organization', 'health center',
  ]);
  if (organizationRaw) {
    const match = organizations.find((item) => normalize(item.name) === normalize(organizationRaw));
    if (match) add('origin_organization_id', 'المؤسسة الجامعة', match.id, 0.95, match.name);
  }

  return { values, suggestions };
}
