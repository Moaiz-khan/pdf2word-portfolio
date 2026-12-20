/* One disposable Web Worker and in-memory filesystem per conversion batch. */
let ocrReply;
self.browser_progress = (text) => postMessage({type: 'progress', text});
self.browser_ocr = (image) => new Promise(resolve => {
  ocrReply = resolve;
  postMessage({type: 'ocr', image});
});

self.onmessage = async ({data}) => {
  if (data.type === 'ocr-result') {
    if (ocrReply) { const resolve = ocrReply; ocrReply = null; resolve(data.text || ''); }
    return;
  }
  if (data.type !== 'convert') return;
  try {
    browser_progress('Loading the local conversion engine. The first visit downloads about 40 MiB…');
    importScripts('./runtime/pyodide.js');
    const pyodide = await loadPyodide({indexURL: new URL('./runtime/', self.location.href).href});
    browser_progress('Loading PDF, image and table libraries… First use may take a few minutes on a slow connection.');
    await pyodide.loadPackage(['pymupdf', 'pillow', 'lxml', 'typing-extensions']);
    // Load the pure Python DOCX wheel without installing from a remote registry.
    browser_progress('Preparing the Word writer…');
    const docx = await fetch('./runtime/python_docx-1.2.0-py3-none-any.whl');
    if (!docx.ok) throw new Error('The Word engine could not be loaded. Please reload.');
    pyodide.unpackArchive(new Uint8Array(await docx.arrayBuffer()), 'zip', {extractDir: '/lib/python3.13/site-packages'});
    for (const file of ['__init__.py', 'conversion/__init__.py', 'conversion/analyzer.py',
                        'conversion/docx_writer.py', 'conversion/text_extractor.py']) {
      const response = await fetch(`./python/app/${file}`);
      if (!response.ok) throw new Error('A conversion module is unavailable. Please reload.');
      const target = `/home/pyodide/app/${file}`;
      pyodide.FS.mkdirTree(target.slice(0, target.lastIndexOf('/')));
      pyodide.FS.writeFile(target, await response.text(), {encoding: 'utf8'});
    }
    pyodide.FS.mkdirTree('/job');
    browser_progress('Reading your PDFs locally…');
    if (!data.files.length || data.files.length > 5) throw new Error('Choose between 1 and 5 PDFs.');
    let total = 0;
    for (let index = 0; index < data.files.length; index++) {
      const file = data.files[index];
      total += file.bytes.byteLength;
      if (!file.name.toLowerCase().endsWith('.pdf')) throw new Error('Only PDF files are supported.');
      if (file.bytes.byteLength > 10 * 1048576 || total > 20 * 1048576) throw new Error('Limit: 10 MiB per PDF, 20 MiB total.');
      pyodide.FS.writeFile(`/job/document-${index + 1}.pdf`, new Uint8Array(file.bytes));
    }
    postMessage({type: 'ready'});
    const source = await fetch('./converter.py');
    if (!source.ok) throw new Error('The conversion adapter is unavailable.');
    await pyodide.runPythonAsync(await source.text());
    const proxy = await pyodide.runPythonAsync('await convert_browser_batch()');
    const [path, warnings] = proxy.toJs();
    proxy.destroy();
    const bytes = pyodide.FS.readFile(path).slice();
    pyodide.FS.unlink(path);
    if (bytes.byteLength > 25 * 1048576) throw new Error('Output exceeds 25 MiB. Try a smaller batch.');
    postMessage({type: 'done', bytes: bytes.buffer, filename: path.slice(1), warnings}, [bytes.buffer]);
  } catch (error) {
    // Include validation messages, but keep runtime tracebacks out of the interface.
    const message = String(error.message || error);
    const validation = message.match(/ValueError: ([^\n]+)/);
    postMessage({type: 'error', text: validation ? validation[1] :
      (error.name === 'PythonError' ? 'This PDF could not be converted in your browser. Try a smaller document.' : message)});
  }
};
