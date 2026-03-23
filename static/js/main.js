'use strict';

const dropZone   = document.getElementById('drop-zone');
const fileInput  = document.getElementById('file-input');
const fileInfo   = document.getElementById('file-info');
const convertBtn = document.getElementById('convert-btn');
const form       = document.getElementById('upload-form');
const spinner    = document.getElementById('spinner');

// ── Drag-and-drop events ──────────────────────────────────────────
['dragenter', 'dragover'].forEach(evt => {
  dropZone.addEventListener(evt, e => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
  });
});

['dragleave', 'drop'].forEach(evt => {
  dropZone.addEventListener(evt, e => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
  });
});

dropZone.addEventListener('drop', e => {
  const files = e.dataTransfer.files;
  if (files.length) {
    setFile(files[0]);
  }
});

// Open file picker when clicking anywhere on the drop-zone (except the label/button)
dropZone.addEventListener('click', e => {
  if (e.target.closest('.btn-outline')) return;
  fileInput.click();
});

fileInput.addEventListener('change', () => {
  if (fileInput.files.length) {
    setFile(fileInput.files[0]);
  }
});

const MAX_SIZE_MB = 10;

function setFile(file) {
  if (!file.name.toLowerCase().endsWith('.csv')) {
    fileInfo.textContent = '⚠️ Solo se permiten archivos .CSV';
    convertBtn.disabled = true;
    return;
  }
  const sizeMB = file.size / (1024 * 1024);
  if (sizeMB > MAX_SIZE_MB) {
    fileInfo.textContent = `⚠️ El archivo supera el límite de ${MAX_SIZE_MB} MB (${sizeMB.toFixed(2)} MB)`;
    convertBtn.disabled = true;
    return;
  }
  // Transfer to the hidden input if dropped
  if (file !== fileInput.files[0]) {
    const dt = new DataTransfer();
    dt.items.add(file);
    fileInput.files = dt.files;
  }
  fileInfo.textContent = `📄 ${file.name}  (${sizeMB.toFixed(2)} MB)`;
  convertBtn.disabled = false;
}

// ── Form submission: show spinner ────────────────────────────────
form.addEventListener('submit', () => {
  spinner.classList.add('active');
  // Hide spinner after a sensible timeout in case of redirect/error
  setTimeout(() => spinner.classList.remove('active'), 15000);
});
