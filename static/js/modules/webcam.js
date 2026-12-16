import { state, elements } from './state.js';
import { showToast } from './toast.js';

let _contourLoopTimer = null;
let _contourRequestInFlight = false;

export async function populateCameraDevices() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(d => d.kind === 'videoinput');
        if (elements.cameraSelect) {
            elements.cameraSelect.innerHTML = '';
            if (videoDevices.length === 0) {
                const opt = document.createElement('option');
                opt.textContent = 'وب‌کمی یافت نشد';
                elements.cameraSelect.appendChild(opt);
            } else {
                videoDevices.forEach((dev, index) => {
                    const opt = document.createElement('option');
                    opt.value = dev.deviceId;
                    opt.textContent = dev.label || `دوربین شماره ${index + 1}`;
                    if (state.selectedCameraId === dev.deviceId) opt.selected = true;
                    elements.cameraSelect.appendChild(opt);
                });
            }
        }
    } catch (e) {
        console.warn('Device enumeration failed:', e);
    }
}

export function clearContourOverlay() {
    const overlay = elements.webcamOverlayCanvas;
    if (!overlay) return;
    const ctx = overlay.getContext('2d');
    if (ctx) ctx.clearRect(0, 0, overlay.width, overlay.height);
}

export function startLiveContourLoop() {
    if (_contourLoopTimer) clearInterval(_contourLoopTimer);
    _contourLoopTimer = setInterval(async () => {
        const overlay = elements.webcamOverlayCanvas;
        const video = elements.webcamVideo;
        if (!overlay || !video) return;
        if (state.currentInputMode !== 'webcam' || state.isProcessing || !state.webcamStream) {
            const ctx = overlay.getContext('2d');
            if (ctx) ctx.clearRect(0, 0, overlay.width, overlay.height);
            return;
        }
        if (video.readyState < 2 || !video.videoWidth || _contourRequestInFlight) return;

        _contourRequestInFlight = true;
        try {
            const offscreen = document.createElement('canvas');
            const scale = Math.min(1, 480 / video.videoWidth);
            offscreen.width = Math.max(1, Math.round(video.videoWidth * scale));
            offscreen.height = Math.max(1, Math.round(video.videoHeight * scale));
            offscreen.getContext('2d').drawImage(video, 0, 0, offscreen.width, offscreen.height);

            const blob = await new Promise(res => offscreen.toBlob(res, 'image/jpeg', 0.7));
            if (!blob) return;

            const fd = new FormData();
            fd.append('file', blob, 'preview.jpg');
            const resp = await fetch('/api/detect-preview', { method: 'POST', body: fd });
            if (!resp.ok) return;
            const data = await resp.json();

            overlay.width = overlay.clientWidth || video.clientWidth;
            overlay.height = overlay.clientHeight || video.clientHeight;
            const ctx = overlay.getContext('2d');
            ctx.clearRect(0, 0, overlay.width, overlay.height);

            if (data.detected && Array.isArray(data.polygon) && data.polygon.length === 4) {
                ctx.beginPath();
                data.polygon.forEach(([nx, ny], idx) => {
                    const px = nx * overlay.width;
                    const py = ny * overlay.height;
                    if (idx === 0) ctx.moveTo(px, py);
                    else ctx.lineTo(px, py);
                });
                ctx.closePath();
                ctx.strokeStyle = data.is_blurry ? '#f59e0b' : '#10b981';
                ctx.lineWidth = 3;
                ctx.stroke();
                ctx.fillStyle = data.is_blurry ? 'rgba(245, 158, 11, 0.08)' : 'rgba(16, 185, 129, 0.08)';
                ctx.fill();
            }
        } catch (_) {
            // Silent ignore on transient preview errors
        } finally {
            _contourRequestInFlight = false;
        }
    }, 900);
}

export async function startWebcam(deviceId = null) {
    try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('Webcam not supported in browser');
        }

        if (state.webcamStream) {
            state.webcamStream.getTracks().forEach(track => track.stop());
        }

        const constraints = {
            video: deviceId
                ? { deviceId: { exact: deviceId } }
                : { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
            audio: false,
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        state.webcamStream = stream;
        elements.webcamVideo.srcObject = stream;
        elements.cameraOffline.classList.add('hidden');

        await populateCameraDevices();
        startLiveContourLoop();
    } catch (err) {
        console.warn('Could not access webcam:', err);
        elements.cameraOffline.classList.remove('hidden');
    }
}

export async function runCountdown(seconds = 3) {
    if (!elements.countdownOverlay || !elements.countdownNumber) return;
    elements.countdownOverlay.classList.remove('hidden');
    for (let s = seconds; s > 0; s--) {
        elements.countdownNumber.textContent = s;
        elements.countdownNumber.classList.remove('animate-bounce');
        void elements.countdownNumber.offsetWidth;
        elements.countdownNumber.classList.add('animate-bounce');
        await new Promise(r => setTimeout(r, 1000));
    }
    elements.countdownOverlay.classList.add('hidden');
}

export function captureWebcamFrame() {
    if (!state.webcamStream) {
        showToast('لطفاً ابتدا دوربین را فعال کنید یا عکسی بارگذاری نمایید.', 'error');
        return Promise.resolve(null);
    }
    const canvas = document.createElement('canvas');
    canvas.width = elements.webcamVideo.videoWidth || 1280;
    canvas.height = elements.webcamVideo.videoHeight || 720;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(elements.webcamVideo, 0, 0, canvas.width, canvas.height);

    return new Promise((resolve) => {
        canvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.94);
    });
}
