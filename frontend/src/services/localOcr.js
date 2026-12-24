let workerPromise = null;
let recognitionInProgress = false;

function deviceImageLimit() {
  const memory = Number(navigator.deviceMemory || 4);
  const cores = Number(navigator.hardwareConcurrency || 4);
  if (memory <= 2 || cores <= 2) return 1600;
  if (memory <= 4 || cores <= 4) return 2200;
  return 3000;
}

async function toOptimizedCanvas(file) {
  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
    if (bitmap.width * bitmap.height > 30_000_000) {
      throw new Error('أبعاد الصورة كبيرة جداً؛ التقطها بدقة أقل أو قصّ الجزء المطلوب');
    }
    const maxDimension = deviceImageLimit();
    const scale = Math.min(1, maxDimension / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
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

async function getWorker(onProgress) {
  if (!workerPromise) {
    workerPromise = import('tesseract.js').then(({ createWorker }) =>
      createWorker('ara+eng', 1, {
        cacheMethod: 'write',
        logger: (message) => {
          if (typeof onProgress === 'function') {
            onProgress({
              status: String(message.status || 'processing'),
              progress: Number.isFinite(message.progress) ? message.progress : 0,
            });
          }
        },
      })
    ).catch((error) => {
      workerPromise = null;
      throw error;
    });
  }
  return workerPromise;
}

export async function recognizeLocalImage(file, onProgress = () => {}) {
  if (!(file instanceof Blob) || !file.type.startsWith('image/')) {
    throw new Error('اختر صورة واضحة بصيغة مدعومة');
  }
  if (file.size > 10 * 1024 * 1024) {
    throw new Error('حجم الصورة يجب ألا يتجاوز 10 ميغابايت');
  }
  if (recognitionInProgress) {
    throw new Error('هناك عملية OCR قيد التنفيذ على هذا الجهاز');
  }

  recognitionInProgress = true;
  let canvas;
  try {
    onProgress({ status: 'تهيئة الصورة محلياً', progress: 0.02 });
    canvas = await toOptimizedCanvas(file);
    onProgress({ status: 'تحميل محرك OCR ونماذج العربية والإنجليزية', progress: 0.05 });
    const worker = await getWorker(onProgress);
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
    recognitionInProgress = false;
  }
}
