const form = document.querySelector('#convert-form');
const input = document.querySelector('#files');
const list = document.querySelector('#file-list');
const status = document.querySelector('#status');
const button = document.querySelector('#convert');
const clear = document.querySelector('#clear');
const download = document.querySelector('#download');
const zone = document.querySelector('#drop-zone');
let selected = [];
let outputUrl;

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
  status.textContent = selected.length ? `${selected.length} file(s) selected.` : 'Ready when you are.';
}
input.addEventListener('change', () => setFiles(input.files));
clear.addEventListener('click', () => { input.value = ''; setFiles([]); });
for (const event of ['dragover', 'dragleave', 'drop']) {
  zone.addEventListener(event, (e) => {
    e.preventDefault();
    zone.classList.toggle('dragging', event === 'dragover');
    if (event === 'drop' && !button.disabled) {
      input.files = e.dataTransfer.files;
      setFiles(e.dataTransfer.files);
    }
  });
}
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  resetDownload();
  if (!selected.length || selected.length > 5 || selected.some(f => !f.name.toLowerCase().endsWith('.pdf'))) {
    status.textContent = 'Choose between 1 and 5 PDF files.';
    return;
  }
  if (selected.some(f => f.size > 10 * 1048576) || selected.reduce((s, f) => s + f.size, 0) > 20 * 1048576) {
    status.textContent = 'Limit: 10 MiB per PDF, 20 MiB per batch.';
    return;
  }
  const data = new FormData();
  selected.forEach(file => data.append('files', file));
  button.disabled = input.disabled = clear.disabled = true;
  form.setAttribute('aria-busy', 'true');
  status.textContent = 'Converting… Please keep this page open (up to 90 seconds).';
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 180000);
  try {
    const response = await fetch('/convert', { method: 'POST', body: data,
      headers: { 'X-PDF2Word-Upload': '1' }, signal: controller.signal });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'The server could not complete the request. Please try again.');
    }
    outputUrl = URL.createObjectURL(await response.blob());
    download.href = outputUrl;
    download.download = selected.length === 1 ? 'document-1.docx' : 'pdf2word-documents.zip';
    download.hidden = false;
    status.textContent = 'Conversion complete. Your download is ready.';
  } catch (error) {
    status.textContent = error.name === 'AbortError' ? 'The request timed out. Please try again.' : error.message;
  } finally {
    clearTimeout(timer);
    button.disabled = input.disabled = clear.disabled = false;
    form.removeAttribute('aria-busy');
  }
});
window.addEventListener('pagehide', resetDownload);
