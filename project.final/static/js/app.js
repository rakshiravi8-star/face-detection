const imageInput = document.getElementById('image-input');
const previewImage = document.querySelector('.image-preview');
const videoElement = document.getElementById('camera-stream');
const canvasElement = document.getElementById('capture-canvas');
const startButton = document.getElementById('start-camera');
const captureButton = document.getElementById('capture-photo');
const stopButton = document.getElementById('stop-camera');
let stream = null;

function updatePreview(src) {
  const previewContainer = document.querySelector('.preview-card');
  if (previewImage) {
    previewImage.src = src;
  } else {
    const img = document.createElement('img');
    img.src = src;
    img.alt = 'Preview image';
    img.className = 'image-preview';
    previewContainer.appendChild(img);
  }
}

function handleFileSelect(event) {
  const file = event.target.files[0];
  if (!file) return;
  const url = URL.createObjectURL(file);
  updatePreview(url);
}

async function startCamera() {
  try {
    console.log('Requesting camera access...');
    stream = await navigator.mediaDevices.getUserMedia({ 
      video: { 
        facingMode: 'environment',
        width: { ideal: 1280 },
        height: { ideal: 720 }
      }, 
      audio: false 
    });
    console.log('✓ Camera access granted');
    videoElement.srcObject = stream;
    videoElement.classList.remove('hidden');
    captureButton.classList.remove('hidden');
    stopButton.classList.remove('hidden');
    startButton.classList.add('hidden');
  } catch (error) {
    console.error('Camera error details:', error);
    console.error('Error name:', error.name);
    console.error('Error message:', error.message);
    
    let errorMsg = 'Unable to access camera. ';
    if (error.name === 'NotAllowedError') {
      errorMsg += 'Permission denied. Please allow camera access in browser settings.';
    } else if (error.name === 'NotFoundError') {
      errorMsg += 'No camera device found.';
    } else if (error.name === 'NotReadableError') {
      errorMsg += 'Camera is already in use or not accessible.';
    } else {
      errorMsg += 'Please use file upload instead.';
    }
    
    alert(errorMsg);
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }
  videoElement.classList.add('hidden');
  captureButton.classList.add('hidden');
  stopButton.classList.add('hidden');
  startButton.classList.remove('hidden');
}

function capturePhoto() {
  if (!stream) return;
  const videoTrack = stream.getVideoTracks()[0];
  if (!videoTrack) return;
  canvasElement.width = videoElement.videoWidth;
  canvasElement.height = videoElement.videoHeight;
  const ctx = canvasElement.getContext('2d');
  ctx.drawImage(videoElement, 0, 0, canvasElement.width, canvasElement.height);
  canvasElement.toBlob((blob) => {
    if (!blob) return;
    const file = new File([blob], `capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(file);
    imageInput.files = dataTransfer.files;
    const url = URL.createObjectURL(blob);
    updatePreview(url);
    stopCamera();
  }, 'image/jpeg', 0.95);
}

if (imageInput) {
  imageInput.addEventListener('change', handleFileSelect);
}
if (startButton) {
  startButton.addEventListener('click', startCamera);
}
if (captureButton) {
  captureButton.addEventListener('click', capturePhoto);
}
if (stopButton) {
  stopButton.addEventListener('click', stopCamera);
}

async function loadLogs(type = 'all') {
  try {
    const response = await fetch(`/get-logs?type=${type}`);
    if (!response.ok) {
      if (response.status === 302) {
        window.location.href = '/login';
        return;
      }
      throw new Error('Failed to load logs');
    }
    const logs = await response.json();
    displayLogs(logs, type);
  } catch (error) {
    console.error('Error loading logs:', error);
    alert('Failed to load logs. Please try again.');
  }
}

function displayLogs(logs, type) {
  if (type === 'alerts') {
    const alertGrid = document.getElementById('alert-grid');
    alertGrid.innerHTML = '';
    
    if (logs.length === 0) {
      alertGrid.innerHTML = '<p style="padding: 20px; color: var(--muted);">No alerts found.</p>';
      return;
    }
    
    logs.forEach(log => {
      const alertItem = document.createElement('div');
      alertItem.className = 'alert-item';
      
      // Build image HTML with fallback
      let imageHtml = '<div class="no-image">No image</div>';
      if (log.image_url) {
        imageHtml = `<img src="${log.image_url}" alt="Alert" class="alert-thumb" onerror="this.style.display='none'; this.nextElementSibling.style.display='block';" /><div class="no-image" style="display:none;">Image unavailable</div>`;
      }
      
      alertItem.innerHTML = `
        <div class="alert-image-small">${imageHtml}</div>
        <div class="alert-details">
          <span>Name: <strong>${log.name}</strong></span>
          <span>Time: <strong>${new Date(log.time).toLocaleString()}</strong></span>
          <span>Status: <strong>${log.status}</strong></span>
        </div>
      `;
      alertGrid.appendChild(alertItem);
    });
  } else {
    // Dashboard table
    const logBody = document.getElementById('log-body');
    logBody.innerHTML = '';
    
    if (logs.length === 0) {
      logBody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px;">No logs found.</td></tr>';
      return;
    }
    
    logs.forEach(log => {
      const row = document.createElement('tr');
      
      // Build image cell with fallback
      let imageCell = 'No image';
      if (log.image_url) {
        imageCell = `<img src="${log.image_url}" alt="Log" class="log-thumb" onerror="this.style.display='none'; this.title='Image unavailable';" />`;
      }
      
      row.innerHTML = `
        <td>${new Date(log.time).toLocaleString()}</td>
        <td>${log.name}</td>
        <td>${log.status}</td>
        <td class="image-cell">${imageCell}</td>
      `;
      logBody.appendChild(row);
    });
  }
}

// Load logs on page load for dashboard and alerts
document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('log-body')) {
    loadLogs('all');
  }
  if (document.getElementById('alert-grid')) {
    loadLogs('alerts');
  }
  
  // Show loading on process form submit
  const processForm = document.querySelector('form[method="post"]');
  if (processForm) {
    processForm.addEventListener('submit', () => {
      const loading = document.getElementById('loading');
      const btn = document.getElementById('process-btn');
      if (loading && btn) {
        loading.style.display = 'block';
        btn.disabled = true;
        btn.textContent = 'Processing...';
      }
    });
  }
});
