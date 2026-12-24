let workerPromise = null;
let recognitionInProgress = false;

export function createProgressDispatcher() {
  let activeCallback = null;
  return {
    setCallback(callback) {
      activeCallback = typeof callback === 'function' ? callback : null;
    },
    publish(message) {
      if (activeCallback) {
        activeCallback({
          status: String(message.status || 'processing'),
          progress: Number.isFinite(message.progress) ? message.progress : 0,
        });
      }
    },
  };
}

const workerProgress = createProgressDispatcher();

function deviceImageLimit() {
  const memory = Number(navigator.deviceMemory || 4);
  const cores = Number(navigator.hardwareConcurrency || 4);
  if (memory <= 2 || cores <= 2) return 1500;
  if (memory <= 4 || cores <= 4) return 2100;
  return 2800;
}

function readU24LE(view, offset) {
  return view.getUint8(offset) | (view.getUint8(offset + 1) << 8) | (view.getUint8(offset + 2) << 16);
}

export async function readImageDimensions(file) {
  const buffer = await file.arrayBuffer();
  const view = new DataView(buffer);
  const bytes = new Uint8Array(buffer);

  // PNG: IHDR dimensions are available without decoding pixel data.
  if (bytes.length >= 24 &&
      bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47) {
    return { width: view.getUint32(16), height: view.getUint32(20) };
  }

  // JPEG: scan marker segments until a Start Of Frame marker is found.
  if (bytes.length >= 4 && bytes[0] === 0xff && bytes[1] === 0xd8) {
    let offset = 2;
    const sofMarkers = new Set([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf]);
    while (offset + 4 < bytes.length) {
      if (bytes[offset] !== 0xff) { offset += 1; continue; }
      while (offset < bytes.length && bytes[offset] === 0xff) offset += 1;
      const marker = bytes[offset++];
      if (marker === 0xd9 || marker === 0xda) break;
      if (marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) continue;
      if (offset + 2 > bytes.length) break;
      const segmentLength = view.getUint16(offset);
      if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
      if (sofMarkers.has(marker) && segmentLength >= 7) {
        return { height: view.getUint16(offset + 3), width: view.getUint16(offset + 5) };
      }
      offset += segmentLength;
    }
  }

  // WebP: VP8X, VP8L and lossy VP8 frame headers.
  if (bytes.length >= 30 &&
      String.fromCharCode(...bytes.slice(0, 4)) === 'RIFF' &&
      String.fromCharCode(...bytes.slice(8, 12)) === 'WEBP') {
    const chunk = String.fromCharCode(...bytes.slice(12, 16));
    if (chunk === 'VP8X') {
      return { width: 1 + readU24LE(view, 24), height: 1 + readU24LE(view, 27) };
    }
    if (chunk === 'VP8L' && bytes[20] === 0x2f && bytes.length >= 25) {
      const b1 = bytes[21], b2 = bytes[22], b3 = bytes[23], b4 = bytes[24];
      return {
        width: 1 + (((b2 & 0x3f) << 8) | b1),
        height: 1 + (((b4 & 0x0f) << 10) | (b3 << 2) | ((b2 & 0xc0) >> 6)),
      };
    }
    if (chunk === 'VP8 ' && bytes.length >= 30 &&
        bytes[23] === 0x9d && bytes[24] === 0x01 && bytes[25] === 0x2a) {
      return {
        width: view.getUint16(26, true) & 0x3fff,
        height: view.getUint16(28, true) & 0x3fff,
      };
    }
  }

  throw new Error('تعذر قراءة أبعاد الصورة أو أن تنسيقها غير مدعوم');
}

async function toOptimizedCanvas(file) {
  const dimensions = await readImageDimensions(file);
  if (!dimensions.width || !dimensions.height ||
      dimensions.width * dimensions.height > 30_000_000) {
    throw new Error('أبعاد الصورة كبيرة جداً؛ التقطها بدقة أقل أو قصّ الجزء المطلوب');
  }

  const maxDimension = deviceImageLimit();
  const scale = Math.min(1, maxDimension / Math.max(dimensions.width, dimensions.height));
  const targetWidth = Math.max(1, Math.round(dimensions.width * scale));
  const targetHeight = Math.max(1, Math.round(dimensions.height * scale));
  let bitmap;
  try {
    // Request decoder-side downscaling so large full-resolution bitmaps are not
    // needlessly retained in the browser's JS heap on low-memory devices.
    bitmap = await createImageBitmap(file, {
      resizeWidth: targetWidth,
      resizeHeight: targetHeight,
      resizeQuality: 'high',
    });
    const canvas = document.createElement('canvas');
    canvas.width = Math.min(targetWidth, bitmap.width);
    canvas.height = Math.min(targetHeight, bitmap.height);
    const context = canvas.getContext('2d', { willReadFrequently: true });
    if (!context) throw new Error('تعذر تهيئة معالجة الصورة على هذا الجهاز');
    context.fillStyle = '#fff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
    const contrast = 1.12;
    for (let i = 0; i < pixels.data.length; i += 4) {
      const gray = Math.round(
        0.299 * pixels.data[i] +
        0.587 * pixels.data[i + 1] +
        0.114 * pixels.data[i + 2]
      );
      const adjusted = Math.max(0, Math.min(255, (gray - 128) * contrast + 128));
      pixels.data[i] = adjusted;
      pixels.data[i + 1] = adjusted;
      pixels.data[i + 2] = adjusted;
      pixels.data[i + 3] = 255;
    }
    context.putImageData(pixels, 0, 0);
    return canvas;
  } finally {
    bitmap?.close?.();
  }
}

async function getWorker() {
  if (!workerPromise) {
    workerPromise = import('tesseract.js').then(({ createWorker }) =>
      createWorker('ara+eng', 1, {
        workerPath: '/ocr/worker.min.js',
        corePath: '/ocr/tesseract-core/',
        workerBlobURL: false,
        cacheMethod: 'write',
        // Resolve the current operation's callback at event time. The worker
        // persists across component mounts, so capturing a component callback
        // here would keep sending progress to an unmounted panel.
        logger: (message) => workerProgress.publish(message),
      })
    ).catch((error) => {
      workerPromise = null;
      throw error;
    });
  }
  return workerPromise;
}

export async function recognizeLocalImage(file, onProgress = () => {}) {
  if (!(file instanceof Blob) ||
      !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    throw new Error('اختر صورة بصيغة JPEG أو PNG أو WebP');
  }
  if (file.size > 10 * 1024 * 1024) {
    throw new Error('حجم الصورة يجب ألا يتجاوز 10 ميغابايت');
  }
  if (recognitionInProgress) {
    throw new Error('هناك عملية OCR قيد التنفيذ على هذا الجهاز');
  }

  recognitionInProgress = true;
  workerProgress.setCallback(onProgress);
  let canvas;
  try {
    onProgress({ status: 'فحص أبعاد الصورة قبل فك الترميز', progress: 0.02 });
    canvas = await toOptimizedCanvas(file);
    onProgress({ status: 'تحميل محرك OCR المحلي ونماذج العربية والإنجليزية', progress: 0.05 });
    const worker = await getWorker();
    const result = await worker.recognize(canvas);
    const text = String(result.data?.text || '').trim();
    if (!text) throw new Error('لم يتم استخراج نص واضح؛ جرّب صورة أوضح وإضاءة أفضل');
    return {
      text,
      confidence: Math.round(Number(result.data?.confidence || 0)),
      wordsDetected: Array.isArray(result.data?.words) ? result.data.words.length : 0,
      language: 'ara+eng',
      processedLocally: true,
    };
  } finally {
    if (canvas) {
      canvas.width = 1;
      canvas.height = 1;
    }
    workerProgress.setCallback(null);
    recognitionInProgress = false;
  }
}
