const form = document.querySelector('#convert-form');
const input = document.querySelector('#files');
const list = document.querySelector('#file-list');
const status = document.querySelector('#status');
const button = document.querySelector('#convert');
const clear = document.querySelector('#clear');
const cancel = document.querySelector('#cancel');
const download = document.querySelector('#download');
const zone = document.querySelector('#drop-zone');
const progress = document.querySelector('#progress');
let selected = [];
let outputUrl;
let active;
let ocrLibrary;

function loadOcrLibrary() {
  if (!ocrLibrary) ocrLibrary = new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = new URL('./vendor/tesseract.min.js', location.href).href;
    script.onload = () => resolve();
    script.onerror = () => { script.remove(); ocrLibrary = null; reject(new Error('OCR library could not load')); };
    document.head.append(script);
  });
  return ocrLibrary;
}

function resetDownload() {
  if (outputUrl) URL.revokeObjectURL(outputUrl);
  outputUrl = undefined;
  download.hidden = true;
  download.removeAttribute('href');
}
function setFiles(files) {
  resetDownload();
  selected = Array.from(files);
  list.replaceChildren();
  for (const file of selected) {
    const item = document.createElement('li');
    item.textContent = `${file.name} · ${(file.size / 1048576).toFixed(2)} MiB`;
    list.append(item);
  }
  status.textContent = selected.length ? `${selected.length} file(s) selected. Nothing has been uploaded.` : 'Ready when you are. Files stay on your device.';
  status.classList.remove('status-error');
}
function dispose(job) {
  clearTimeout(job.timer);
  job.worker?.terminate();
  job.ocr?.terminate();
  active = null;
  button.disabled = input.disabled = clear.disabled = false;
  cancel.hidden = true;
  if (progress) progress.hidden = true;
  button.textContent = 'Convert to Word →';
  form.removeAttribute('aria-busy');
}
input.addEventListener('change', () => setFiles(input.files));
clear.addEventListener('click', () => { input.value = ''; setFiles([]); });
cancel.addEventListener('click', () => {
  if (active) dispose(active);
  status.textContent = 'Cancelled. Temporary conversion data has been released.';
});
for (const event of ['dragover', 'dragleave', 'drop']) {
  zone.addEventListener(event, e => {
    e.preventDefault();
    zone.classList.toggle('dragging', event === 'dragover');
    if (event === 'drop' && !active) { input.files = e.dataTransfer.files; setFiles(e.dataTransfer.files); }
  });
}

async function recognize(job, image) {
  let timer;
  try {
    const text = await Promise.race([
      (async () => {
        await loadOcrLibrary();
        if (active !== job) return '';
        if (!job.ocr) job.ocr = await Tesseract.createWorker('eng', 1, {
          workerPath: new URL('./vendor/worker.min.js', location.href).href,
          corePath: new URL('./vendor/core/', location.href).href,
          langPath: new URL('./vendor/lang', location.href).href,
          workerBlobURL: false, cacheMethod: 'none',
          logger: message => { if (active === job && message.status) status.textContent = `OCR: ${message.status}…`; }
        });
        if (active !== job) { await job.ocr.terminate(); return ''; }
        return (await job.ocr.recognize(image)).data.text;
      })(),
      new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('OCR timeout')), 30000); })
    ]);
    return text;
  } catch {
    job.ocr?.terminate();
    job.ocr = null;
    return ''; // Same page-image fallback as the desktop converter.
  } finally { clearTimeout(timer); }
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (active) return;
  resetDownload();
  status.classList.remove('status-error');
  if (!selected.length || selected.length > 5 || selected.some(f => !f.name.toLowerCase().endsWith('.pdf'))) {
    status.textContent = 'Choose between 1 and 5 PDF files.'; return;
  }
  if (selected.some(f => f.size > 10 * 1048576) || selected.reduce((sum, f) => sum + f.size, 0) > 20 * 1048576) {
    status.textContent = 'Limit: 10 MiB per PDF, 20 MiB per batch.'; return;
  }
  if (!window.Worker || !window.WebAssembly) { status.textContent = 'Use a current browser with WebAssembly and Web Worker support.'; return; }
  button.disabled = input.disabled = clear.disabled = true;
  button.textContent = 'Starting…';
  cancel.hidden = false;
  if (progress) progress.hidden = false;
  form.setAttribute('aria-busy', 'true');
  status.textContent = 'Starting conversion on your device…';
  const job = {worker: null, ocr: null};
  active = job;
  const fail = text => {
    if (active === job) {
      dispose(job);
      status.textContent = text;
      status.classList.add('status-error');
    }
  };
  try {
    job.worker = new Worker(new URL('./worker.js?v=startup2', location.href));
  } catch {
    fail('Your browser could not start the converter. Open this site in a regular Chrome, Edge, Firefox or Safari tab, then try again.');
    return;
  }
  job.timer = setTimeout(() => fail('Engine loading timed out. Check your connection and try again.'), 180000);
  button.textContent = 'Loading engine…';
  status.textContent = 'Loading the conversion engine. First use downloads about 40 MiB; please keep this tab open.';
  job.worker.onerror = () => fail('The conversion engine could not start. Reload or try a smaller PDF in a current browser.');
  job.worker.onmessage = async ({data}) => {
    if (active !== job) return;
    if (data.type === 'progress') status.textContent = data.text;
    if (data.type === 'ready') {
      button.textContent = 'Converting…';
      clearTimeout(job.timer);
      job.timer = setTimeout(() => fail('Conversion exceeded 90 seconds. Try fewer or simpler pages.'), 90000);
    }
    if (data.type === 'ocr') {
      const text = await recognize(job, data.image);
      if (active === job) job.worker.postMessage({type: 'ocr-result', text});
    }
    if (data.type === 'error') fail(data.text);
    if (data.type === 'done') {
      const zip = data.filename.endsWith('.zip');
      outputUrl = URL.createObjectURL(new Blob([data.bytes], {type: zip ? 'application/zip' : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}));
      download.href = outputUrl;
      download.download = data.filename;
      download.textContent = zip ? 'Download Word documents (.zip) ↓' : 'Download Word document (.docx) ↓';
      download.hidden = false;
      dispose(job);
      status.textContent = data.warnings ? `Conversion complete. Click Download below. ${data.warnings} scanned page(s) were saved as images because OCR returned no text.` : 'Conversion complete. Click Download below to save your Word document.';
    }
  };
  try {
    const files = await Promise.all(selected.map(async file => ({name: file.name, bytes: await file.arrayBuffer()})));
    if (active === job) job.worker.postMessage({type: 'convert', files}, files.map(f => f.bytes));
  } catch { fail('A selected file could not be read. Please select it again.'); }
});
window.addEventListener('pagehide', () => { if (active) dispose(active); resetDownload(); });
button.disabled = false;
button.textContent = 'Convert to Word →';
status.textContent = 'Ready when you are. Files stay on your device.';
