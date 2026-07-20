(() => {
  const el = id => document.getElementById(id);
  const cfg = el('app-config');
  if (!cfg) return;
  const maxBytes = Number(cfg.dataset.maxBytes || 10485760);
  const modelReady = cfg.dataset.modelReady === 'true';
  const allowed = JSON.parse(cfg.dataset.extensions || '[]').map(x => x.toLowerCase());
  let selectedFile = null;
  let stream = null;
  let locationData = null;

  const setFeedback = (message, type = 'danger') => {
    const box = el('feedback');
    box.textContent = message;
    box.className = `alert alert-${type} mt-3`;
  };
  const clearFeedback = () => { el('feedback').className = 'alert d-none mt-3'; el('feedback').textContent = ''; };
  const stopCamera = () => { if (stream) { stream.getTracks().forEach(track => track.stop()); stream = null; } };
  const updateButton = () => { el('detect-button').disabled = !modelReady; };
  const showValidation = () => { const modal = el('validation-modal'); modal.classList.remove('d-none'); setTimeout(() => el('close-validation').focus(), 0); };
  const closeValidation = () => el('validation-modal').classList.add('d-none');
  el('close-validation').addEventListener('click', closeValidation);
  el('validation-modal').addEventListener('click', event => { if (event.target.id === 'validation-modal') closeValidation(); });
  el('continue-welcome').addEventListener('click', async () => {
    const status = el('permission-status'); const wantsCamera = el('permission-camera').checked; const wantsLocation = el('permission-location').checked; const notes = [];
    if (wantsCamera && navigator.mediaDevices?.getUserMedia) { try { const permissionStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false }); permissionStream.getTracks().forEach(track => track.stop()); notes.push('kamera diizinkan'); } catch { notes.push('kamera ditolak atau tidak tersedia'); } }
    else if (wantsCamera) notes.push('browser tidak mendukung kamera');
    if (wantsLocation && navigator.geolocation) await new Promise(resolve => navigator.geolocation.getCurrentPosition(() => { notes.push('lokasi diizinkan'); resolve(); }, () => { notes.push('lokasi ditolak'); resolve(); }, { enableHighAccuracy: true, timeout: 10000 }));
    status.textContent = notes.length ? notes.join(' · ') : 'Anda dapat memberikan izin nanti saat menggunakan kamera.';
    setTimeout(() => el('welcome-modal').classList.add('d-none'), 500);
  });
  const preview = (file, target) => { target.src = URL.createObjectURL(file); target.classList.remove('d-none'); };

  el('image-input').addEventListener('change', event => {
    const file = event.target.files[0];
    if (!file) return;
    const ext = file.name.split('.').pop().toLowerCase();
    if (!allowed.includes(ext) || file.size === 0 || file.size > maxBytes) {
      selectedFile = null; updateButton(); setFeedback('File harus berupa JPG, JPEG, PNG, WEBP dan tidak melebihi batas ukuran.'); return;
    }
    selectedFile = file; preview(file, el('upload-preview')); el('upload-preview-wrap').classList.remove('d-none'); clearFeedback(); updateButton();
  });

  const openCamera = async () => {
    locationData = null;
    const locationStatus = el('location-status');
    locationStatus.textContent = 'Meminta izin lokasi…';
    if (navigator.geolocation) navigator.geolocation.getCurrentPosition(pos => { locationData = { latitude: pos.coords.latitude, longitude: pos.coords.longitude }; locationStatus.textContent = `Lokasi: ${locationData.latitude.toFixed(6)}, ${locationData.longitude.toFixed(6)}`; }, () => { locationStatus.textContent = 'Lokasi tidak tersedia (izin ditolak atau tidak didukung).'; }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 });
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('Browser tidak mendukung kamera.');
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
      const video = el('camera-video'); video.srcObject = stream; video.onloadedmetadata = () => video.play().catch(() => {}); el('camera-stage').classList.remove('d-none');
    } catch (error) { setFeedback(error.message || 'Kamera tidak dapat diakses.'); }
  };
  document.querySelectorAll('[data-bs-toggle="tab"]').forEach(tab => tab.addEventListener('shown.bs.tab', event => { stopCamera(); selectedFile = null; updateButton(); if (event.target.id === 'camera-tab') openCamera(); }));

  el('detect-button').addEventListener('click', async () => {
    if (!modelReady) return;
    if (!selectedFile && stream) {
      const video = el('camera-video'), canvas = el('camera-canvas');
      if (video.readyState < 2 || !video.videoWidth || !video.videoHeight) {
        setFeedback('Kamera belum siap, tunggu sampai preview menampilkan gambar lalu coba lagi.'); return;
      }
      await new Promise(resolve => setTimeout(resolve, 250));
      canvas.width = video.videoWidth; canvas.height = video.videoHeight;
      const context = canvas.getContext('2d', { alpha: false });
      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.92));
      selectedFile = new File([blob], 'camera.jpg', { type: 'image/jpeg' }); stopCamera();
      el('camera-preview').src = URL.createObjectURL(selectedFile); el('camera-preview').classList.remove('d-none'); video.classList.add('d-none');
    }
    if (!selectedFile) { showValidation(); return; }
    const button = el('detect-button'), spinner = el('loading-spinner'); button.disabled = true; spinner.classList.remove('d-none'); clearFeedback();
      const data = new FormData(); data.append('image', selectedFile); data.append('source_type', selectedFile.name === 'camera.jpg' ? 'camera' : 'upload'); data.append('confidence', '0.30');
      if (locationData) { data.append('latitude', locationData.latitude); data.append('longitude', locationData.longitude); }
    try {
      const response = await fetch('/detect', { method: 'POST', body: data }); const result = await response.json();
      if (!response.ok || !result.success) throw new Error(result.message || 'Deteksi gagal.');
      el('result-original').src = result.original_image_url; el('result-annotated').src = result.result_image_url; el('total-detections').textContent = result.total_detections; el('processing-time').textContent = `${result.processing_time_ms} ms`; el('result-location').textContent = result.location ? `${result.location.latitude.toFixed(6)}, ${result.location.longitude.toFixed(6)}` : 'Tidak tersedia';
      const summary = el('class-summary'); summary.textContent = ''; Object.entries(result.class_summary).forEach(([name, count]) => { const li = document.createElement('li'); li.textContent = `${name}: ${count}`; summary.appendChild(li); }); el('no-detections').classList.toggle('d-none', result.total_detections > 0);
      const body = el('detections-body'); body.textContent = ''; result.detections.forEach((d, i) => { const row = document.createElement('tr'); [i + 1, d.class_id, d.class_name, `${(d.confidence * 100).toFixed(1)}%`, `${d.box.x1}, ${d.box.y1}, ${d.box.x2}, ${d.box.y2}`].forEach(value => { const cell = document.createElement('td'); cell.textContent = value; row.appendChild(cell); }); body.appendChild(row); }); el('results').classList.remove('d-none'); setFeedback(result.message, 'success');
    } catch (error) { setFeedback(error.message); } finally { spinner.classList.add('d-none'); updateButton(); }
  });
  el('reset-button').addEventListener('click', () => { const cameraActive = el('camera-tab').classList.contains('active'); stopCamera(); selectedFile = null; el('image-input').value = ''; el('upload-preview').removeAttribute('src'); el('upload-preview-wrap').classList.add('d-none'); el('camera-preview').removeAttribute('src'); el('camera-preview').classList.add('d-none'); el('camera-video').classList.remove('d-none'); el('camera-stage').classList.toggle('d-none', !cameraActive); el('results').classList.add('d-none'); el('detections-body').textContent = ''; el('class-summary').textContent = ''; el('no-detections').classList.add('d-none'); clearFeedback(); updateButton(); if (cameraActive) openCamera(); });
  window.addEventListener('beforeunload', stopCamera); updateButton();
})();
