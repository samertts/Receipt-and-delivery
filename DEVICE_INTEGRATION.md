# تكامل الأجهزة الطرفية | Peripheral Device Integration

## 1. الهدف | Purpose

**العربية:** يستخدم BLS-Track نهج web-first لتقليل تثبيت البرامج المحلية، مع جعل الوصول إلى الأجهزة الحساسة اختيارياً ومقيداً. صفحة مركز الأجهزة هي `/devices` وتتطلب صلاحية `use_devices`.

**English:** BLS-Track uses a web-first approach to minimize local software installation while keeping sensitive device access optional and restricted. The Device Centre is available at `/devices` and requires the `use_devices` permission.

لا يستطيع المتصفح التحكم الصامت أو الكامل بكل أجهزة USB أو الطابعات الحرارية أو المنافذ التسلسلية. الميزات تعتمد على موافقة المستخدم ودعم المتصفح ونظام التشغيل.
A browser cannot silently or fully control all USB devices, thermal printers or serial ports. Features depend on user permission and browser/OS support.

## 2. الوظائف والتوافق | Capabilities and compatibility

| الوظيفة / Capability | التنفيذ / Implementation | القيود / Constraints |
|---|---|---|
| الكاميرا والباركود / Camera and barcode | `getUserMedia` + ZXing | HTTPS أو localhost وإذن الكاميرا. / HTTPS or localhost and camera permission. |
| قارئ USB / USB scanner | Keyboard-wedge | يرسل الرمز كإدخال لوحة مفاتيح إلى الحقل النشط. / Sends the code as keyboard input to the focused field. |
| OCR | Tesseract.js داخل المتصفح / In-browser Tesseract.js | يبدأه المستخدم صراحة؛ النص قابل للتحرير ولا يحفظ تلقائياً. / User-initiated; editable output, never auto-saved. |
| NFC | Web NFC / `NDEFReader` | اختياري؛ غالباً Android Chromium فقط مع HTTPS. / Optional; generally Android Chromium with HTTPS. |
| الطباعة / Printing | `window.print()` | اختيار الطابعة والحجم عبر نافذة النظام. / Printer and paper size selected in OS dialog. |
| حرارية أو USB/Serial / Thermal or USB/Serial | جسر محلي اختياري / Optional local bridge | غير متاح مباشرة للمتصفح؛ يحتاج خدمة محلية موثوقة ومصادقاً عليها. / Not directly available to browsers; requires a trusted authenticated local service. |

## 3. الخصوصية والأمن | Privacy and security

تتم معالجة OCR محلياً في المتصفح بعد اختيار الصورة صراحة؛ لا ترفع الصورة إلى الخادم في المسار الحالي. يجب مراجعة النص المستخرج قبل نسخه، ولا يعتمد آلياً في بيانات ذات أثر قانوني أو سريري.
OCR is processed locally in the browser after explicit image selection; the current workflow does not upload the image to the server. Review extracted text before copying it; never auto-apply it to legally or clinically significant fields.

أي جسر محلي مستقبلي يجب أن:
Any future local bridge must:

- يستمع إلى `127.0.0.1` فقط. / Bind to `127.0.0.1` only.
- يستخدم رمز اقتران أو اعتماداً سرياً لكل تثبيت. / Use a per-installation pairing token or secret.
- يتحقق من Origin من قائمة مضبوطة. / Validate Origin against an allow-list.
- يوفر فحص صحة لا يكشف بيانات حساسة. / Expose a health check without sensitive data.
- يمنع الطباعة الخام غير المصادق عليها. / Reject unauthenticated raw printing.
- لا يفتح منفذاً على الشبكة المحلية أو الإنترنت. / Never expose a network/LAN or public Internet listener.

## 4. خطوات الاستخدام | Usage steps

1. افتح النظام عبر HTTPS في الإنتاج أو localhost أثناء التطوير. / Open the system over HTTPS in production or localhost during development.
2. افتح `/devices` بحساب يملك الصلاحية. / Open `/devices` using an authorized account.
3. امنح إذن الكاميرا عند الطلب، أو استخدم قارئ USB على الحقل النشط. / Grant camera permission when prompted, or scan into the focused field with a USB keyboard-wedge scanner.
4. اختر صورة لتشغيل OCR يدوياً ثم راجع النص. / Select an image to run OCR manually, then review the output.
5. استخدم NFC فقط على جهاز ومتصفح متوافقين وبعد الضغط على زر القراءة. / Use NFC only on a compatible device/browser after explicitly starting a read.
6. للطباعة استخدم نافذة النظام واختر الطابعة. / Use the OS print dialog and select the printer.

## 5. المراجع | References

- [ZXing browser](https://github.com/zxing-js/browser) — قارئ باركود للمتصفح / Browser barcode reader.
- [Tesseract.js](https://github.com/naptha/tesseract.js) — OCR متعدد اللغات / Multilingual OCR.
- [MDN getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia) — صلاحيات الكاميرا / Camera permissions.
- [MDN Web NFC](https://developer.mozilla.org/en-US/docs/Web/API/Web_NFC_API) — واجهة NFC وحدودها / NFC API and compatibility.
