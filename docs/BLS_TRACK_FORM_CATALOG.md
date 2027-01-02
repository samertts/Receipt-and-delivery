# BLS-Track Form Catalogue — Initial Draft Set

These definitions are starter drafts to help the directorate configure the system. They are **not approved clinical forms** and must not be published for operational use until the relevant laboratory, primary-health-care and public-health owners review the fields, consent/legal basis, retention period, transport limits and acceptance criteria.

The seed script inserts these templates as `draft` records only:

`cd backend && python scripts/seed_bls_templates.py`

## Newborn screening (NBS)

- **NBS-001 — Newborn screening collection:** coded newborn reference, date/time of birth and collection, birth weight, gestational age, prematurity, transfusion-before-collection flag, filter-paper lot, card barcode and collector code.
- **NBS-002 — Dried blood spot quality check:** card barcode, completeness/saturation, layered spots, contamination, drying check, quality decision and note.
- **NBS-003 — Repeat collection follow-up:** original card barcode, reason, notification time, due date and follow-up state.
- **NBS-004 — NBS dispatch/receipt manifest:** shipment number, card counts and dispatch/receipt timestamps.

Do not store the newborn's name, mother's name, phone number or national ID in the generic form payload. Use the approved local patient/newborn reference and the authorized identity system separately. Do not print a label over the DBS collection circles or manufacturer-required information.

## Primary health-care laboratory forms

- **PHC-001:** general laboratory request with local patient reference, requested test codes, priority, collection time, requesting unit and brief clinical note.
- **PHC-002:** blood collection metadata (tube type, time, collection site and visible hemolysis observation).
- **PHC-003:** urine collection metadata (collection method, time, sealed container and visible contamination).
- **PHC-004:** stool collection metadata (time, container, preservative flag and visible contamination).
- **PHC-005:** sputum/respiratory referral (sequence, time, sealed container, leakage and program reference).
- **PHC-006:** swab referral (site, time, transport medium and leakage observation).
- **PHC-007:** communicable-disease surveillance sample referral with event reference and urgency.
- **PHC-008:** sector specimen consolidation manifest.

## Dynamic form builder contract

The builder allows only safe field types: `text`, `number`, `date`, `datetime`, `boolean` and `select`. Each template has a code and immutable version. A new revision is a new draft; a published version is never edited in place. Submissions store the exact template version used.

No arbitrary HTML, JavaScript, file upload, hidden calculation, or external URL field is permitted in the initial builder. The API validates field keys, types, required values and select options. Form rendering must use escaped text bindings, not raw HTML.

## Additional templates to configure after field review

Possible later additions include antenatal testing referrals, anemia screening, diabetes screening, urinalysis/culture, stool microscopy/parasite testing, malaria microscopy, blood culture, other culture/swab pathways, outbreak investigation specimens, water/food/environmental samples and other national programs. Availability depends on the authorized testing menu and actual receiving laboratory. Do not activate a test or specimen type merely because it appears in this catalogue.
