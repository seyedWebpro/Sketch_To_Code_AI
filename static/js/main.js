/**
 * Sketch to Live Code AI - Client Controller v2.1
 */

// Application State
const state = {
    webcamStream: null,
    currentInputMode: 'webcam', // 'webcam' | 'upload'
    selectedFile: null,
    selectedCameraId: '',
    generatedHtml: '',
    generatedReactJsx: '',
    activeCodeTab: 'html', // 'html' | 'react'
    history: [], // For iterative refinement Undo stack
    maxHistory: 15,
    isProcessing: false,
    apiKeyConfigured: false,
    rawImageUrl: '',
    procImageUrl: ''
};

// DOM Elements
const elements = {
    webcamVideo: document.getElementById('webcamVideo'),
    webcamContainer: document.getElementById('webcamContainer'),
    uploadContainer: document.getElementById('uploadContainer'),
    cameraOffline: document.getElementById('cameraOffline'),
    btnStartCamera: document.getElementById('btnStartCamera'),
    cameraSelect: document.getElementById('cameraSelect'),
    chkCountdown: document.getElementById('chkCountdown'),
    countdownOverlay: document.getElementById('countdownOverlay'),
    countdownNumber: document.getElementById('countdownNumber'),
    tabWebcam: document.getElementById('tabWebcam'),
    tabUpload: document.getElementById('tabUpload'),
    dropZone: document.getElementById('dropZone'),
    fileInput: document.getElementById('fileInput'),
    uploadedImage: document.getElementById('uploadedImage'),
    uploadPreviewWrapper: document.getElementById('uploadPreviewWrapper'),
    btnClearUpload: document.getElementById('btnClearUpload'),
    btnCaptureAndConvert: document.getElementById('btnCaptureAndConvert'),
    btnConvertText: document.getElementById('btnConvertText'),
    customPrompt: document.getElementById('customPrompt'),
    liveFrame: document.getElementById('liveFrame'),
    frameWrapper: document.getElementById('frameWrapper'),
    rawCodeTextarea: document.getElementById('rawCodeTextarea'),
    codeLengthBadge: document.getElementById('codeLengthBadge'),
    loadingOverlay: document.getElementById('loadingOverlay'),
    loadingStatusText: document.getElementById('loadingStatusText'),
    refinePromptInput: document.getElementById('refinePromptInput'),
    btnSendRefinement: document.getElementById('btnSendRefinement'),
    btnUndoRefine: document.getElementById('btnUndoRefine'),
    btnViewDesktop: document.getElementById('btnViewDesktop'),
    btnViewTablet: document.getElementById('btnViewTablet'),
    btnViewMobile: document.getElementById('btnViewMobile'),
    tabPreview: document.getElementById('tabPreview'),
    tabCode: document.getElementById('tabCode'),
    codePanel: document.getElementById('codePanel'),
    btnCopyCode: document.getElementById('btnCopyCode'),
    btnDownloadHtml: document.getElementById('btnDownloadHtml'),
    btnOpenNewTab: document.getElementById('btnOpenNewTab'),
    btnOpenApiModal: document.getElementById('btnOpenApiModal'),
    btnCloseApiModal: document.getElementById('btnCloseApiModal'),
    apiKeyModal: document.getElementById('apiKeyModal'),
    inputApiKey: document.getElementById('inputApiKey'),
    btnSaveApiKey: document.getElementById('btnSaveApiKey'),
    apiKeyStatusText: document.getElementById('apiKeyStatusText'),
    btnSampleGallery: document.getElementById('btnSampleGallery'),
    sampleGalleryModal: document.getElementById('sampleGalleryModal'),
    btnCloseGalleryModal: document.getElementById('btnCloseGalleryModal'),
    cvInspectionDrawer: document.getElementById('cvInspectionDrawer'),
    rawSnapshotThumb: document.getElementById('rawSnapshotThumb'),
    processedSnapshotThumb: document.getElementById('processedSnapshotThumb'),
    cvStatusBadge: document.getElementById('cvStatusBadge'),
    systemToast: document.getElementById('systemToast'),
    toastMessage: document.getElementById('toastMessage'),
    toastIcon: document.getElementById('toastIcon'),
    subtabHtml: document.getElementById('subtabHtml'),
    subtabReact: document.getElementById('subtabReact'),
    btnApplyCodeChanges: document.getElementById('btnApplyCodeChanges'),
    btnZoomRaw: document.getElementById('btnZoomRaw'),
    btnZoomProc: document.getElementById('btnZoomProc'),
    cvLightboxModal: document.getElementById('cvLightboxModal'),
    btnCloseCvLightbox: document.getElementById('btnCloseCvLightbox'),
    lightboxRawImg: document.getElementById('lightboxRawImg'),
    lightboxProcImg: document.getElementById('lightboxProcImg')
};

// Initialize Application
document.addEventListener('DOMContentLoaded', async () => {
    setupEventListeners();
    await checkApiStatus();
    startWebcam();
    loadDefaultInitialApp();
});

// Toast notification helper
function showToast(message, type = 'success') {
    elements.toastMessage.textContent = message;
    if (type === 'error') {
        elements.toastIcon.setAttribute('data-lucide', 'alert-circle');
        elements.toastIcon.className = 'w-4 h-4 text-rose-400';
    } else if (type === 'info') {
        elements.toastIcon.setAttribute('data-lucide', 'info');
        elements.toastIcon.className = 'w-4 h-4 text-indigo-400';
    } else {
        elements.toastIcon.setAttribute('data-lucide', 'check-circle');
        elements.toastIcon.className = 'w-4 h-4 text-emerald-400';
    }
    lucide.createIcons();
    
    elements.systemToast.classList.remove('opacity-0', 'pointer-events-none');
    setTimeout(() => {
        elements.systemToast.classList.add('opacity-0', 'pointer-events-none');
    }, 3200);
}

// Check Backend API Status
async function checkApiStatus() {
    try {
        const res = await fetch('/api/status');
        if (res.ok) {
            const data = await res.json();
            state.apiKeyConfigured = data.has_key;
            if (data.has_key) {
                elements.apiKeyStatusText.textContent = 'جمینای ۲.۰ متصل است';
                elements.apiKeyStatusText.classList.add('text-emerald-400');
            } else {
                elements.apiKeyStatusText.textContent = 'تنظیم کلید هوش مصنوعی';
            }
        }
    } catch (e) {
        console.warn('API status check offline:', e);
    }
}

// Enumerate and Populate Available Cameras
async function populateCameraDevices() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(d => d.kind === 'videoinput');
        if (elements.cameraSelect) {
            elements.cameraSelect.innerHTML = '';
            if (videoDevices.length === 0) {
                const opt = document.createElement('option');
                opt.value = '';
                opt.textContent = 'دوربینی یافت نشد';
                elements.cameraSelect.appendChild(opt);
                return;
            }
            videoDevices.forEach((device, index) => {
                const opt = document.createElement('option');
                opt.value = device.deviceId;
                opt.textContent = device.label || `وب‌کم ${index + 1}`;
                if (state.selectedCameraId === device.deviceId || (!state.selectedCameraId && index === 0)) {
                    opt.selected = true;
                }
                elements.cameraSelect.appendChild(opt);
            });
        }
    } catch (err) {
        console.warn('Error enumerating video devices:', err);
    }
}

// Start Webcam Feed with optional deviceId
async function startWebcam(deviceId = null) {
    try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('Webcam not supported in browser');
        }

        // Stop existing active tracks
        if (state.webcamStream) {
            state.webcamStream.getTracks().forEach(track => track.stop());
        }

        const constraints = {
            video: deviceId 
                ? { deviceId: { exact: deviceId } } 
                : { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
            audio: false
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        state.webcamStream = stream;
        elements.webcamVideo.srcObject = stream;
        elements.cameraOffline.classList.add('hidden');

        // Refresh camera list with granted permissions (labels now available)
        await populateCameraDevices();

    } catch (err) {
        console.warn('Could not access webcam:', err);
        elements.cameraOffline.classList.remove('hidden');
    }
}

// 3-Second Anti-Shake Countdown Animation
async function runCountdown(seconds = 3) {
    if (!elements.countdownOverlay || !elements.countdownNumber) return;
    elements.countdownOverlay.classList.remove('hidden');
    for (let s = seconds; s > 0; s--) {
        elements.countdownNumber.textContent = s;
        elements.countdownNumber.classList.remove('animate-bounce');
        void elements.countdownNumber.offsetWidth; // Force CSS reflow
        elements.countdownNumber.classList.add('animate-bounce');
        await new Promise(r => setTimeout(r, 1000));
    }
    elements.countdownOverlay.classList.add('hidden');
}

// Capture Snapshot from Webcam Video
function captureWebcamFrame() {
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
        canvas.toBlob((blob) => {
            resolve(blob);
        }, 'image/jpeg', 0.94);
    });
}

// Setup Event Listeners
function setupEventListeners() {
    // Mode Switcher (Webcam vs Upload)
    elements.tabWebcam.addEventListener('click', () => {
        state.currentInputMode = 'webcam';
        elements.tabWebcam.className = 'flex-1 py-2 text-xs font-semibold rounded-lg bg-indigo-600 text-white flex items-center justify-center gap-2 transition shadow-sm';
        elements.tabUpload.className = 'flex-1 py-2 text-xs font-semibold rounded-lg text-slate-400 hover:text-slate-200 flex items-center justify-center gap-2 transition';
        elements.webcamContainer.classList.remove('hidden');
        elements.uploadContainer.classList.add('hidden');
        elements.btnConvertText.textContent = 'ثبت عکس و تبدیل به نرم‌افزار زنده (کلید Space)';
        if (!state.webcamStream) startWebcam();
    });

    elements.tabUpload.addEventListener('click', () => {
        state.currentInputMode = 'upload';
        elements.tabUpload.className = 'flex-1 py-2 text-xs font-semibold rounded-lg bg-indigo-600 text-white flex items-center justify-center gap-2 transition shadow-sm';
        elements.tabWebcam.className = 'flex-1 py-2 text-xs font-semibold rounded-lg text-slate-400 hover:text-slate-200 flex items-center justify-center gap-2 transition';
        elements.uploadContainer.classList.remove('hidden');
        elements.webcamContainer.classList.add('hidden');
        elements.btnConvertText.textContent = 'تبدیل تصویر بارگذاری‌شده به نرم‌افزار زنده';
    });

    elements.btnStartCamera.addEventListener('click', startWebcam);

    // File Upload Handlers
    elements.dropZone.addEventListener('click', () => elements.fileInput.click());
    elements.fileInput.addEventListener('change', handleFileSelected);
    
    // Drag & Drop
    elements.dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.dropZone.classList.add('border-indigo-500', 'bg-indigo-500/5');
    });
    elements.dropZone.addEventListener('dragleave', () => {
        elements.dropZone.classList.remove('border-indigo-500', 'bg-indigo-500/5');
    });
    elements.dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.dropZone.classList.remove('border-indigo-500', 'bg-indigo-500/5');
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            state.selectedFile = e.dataTransfer.files[0];
            showUploadedPreview(state.selectedFile);
        }
    });

    elements.btnClearUpload.addEventListener('click', () => {
        state.selectedFile = null;
        elements.fileInput.value = '';
        elements.uploadPreviewWrapper.classList.add('hidden');
        elements.dropZone.classList.remove('hidden');
    });

    // Spacebar capture & Ctrl+Enter shortcut
    document.addEventListener('keydown', (e) => {
        if (e.code === 'Space' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
            e.preventDefault();
            if (!state.isProcessing) {
                convertCurrentSketch();
            }
        } else if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            if (!state.isProcessing) {
                convertCurrentSketch();
            }
        } else if (e.key === 'Escape') {
            elements.apiKeyModal.classList.add('hidden');
            elements.sampleGalleryModal.classList.add('hidden');
            elements.cvLightboxModal.classList.add('hidden');
        }
    });

    // Capture & Convert Button
    elements.btnCaptureAndConvert.addEventListener('click', convertCurrentSketch);

    // Viewport Switcher
    elements.btnViewDesktop.addEventListener('click', () => {
        elements.frameWrapper.className = 'w-full h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-desktop';
        setActiveViewportBtn(elements.btnViewDesktop);
    });
    elements.btnViewTablet.addEventListener('click', () => {
        elements.frameWrapper.className = 'h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-tablet';
        setActiveViewportBtn(elements.btnViewTablet);
    });
    elements.btnViewMobile.addEventListener('click', () => {
        elements.frameWrapper.className = 'h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-mobile';
        setActiveViewportBtn(elements.btnViewMobile);
    });

    // Live vs Code Tabs
    elements.tabPreview.addEventListener('click', () => {
        elements.tabPreview.className = 'px-3 py-1 rounded-md font-semibold bg-indigo-600 text-white transition flex items-center gap-1.5';
        elements.tabCode.className = 'px-3 py-1 rounded-md font-medium text-slate-400 hover:text-slate-200 transition flex items-center gap-1.5';
        elements.frameWrapper.classList.remove('hidden');
        elements.codePanel.classList.add('hidden');
    });
    elements.tabCode.addEventListener('click', () => {
        elements.tabCode.className = 'px-3 py-1 rounded-md font-semibold bg-indigo-600 text-white transition flex items-center gap-1.5';
        elements.tabPreview.className = 'px-3 py-1 rounded-md font-medium text-slate-400 hover:text-slate-200 transition flex items-center gap-1.5';
        elements.frameWrapper.classList.add('hidden');
        elements.codePanel.classList.remove('hidden');
    });

    // Code Editor Subtabs (HTML vs React JSX)
    elements.subtabHtml.addEventListener('click', () => {
        state.activeCodeTab = 'html';
        elements.subtabHtml.className = 'px-2.5 py-1 rounded bg-indigo-600 text-white font-medium text-[11px] transition';
        elements.subtabReact.className = 'px-2.5 py-1 rounded text-slate-400 hover:text-white font-medium text-[11px] transition';
        elements.rawCodeTextarea.value = state.generatedHtml;
        updateCodeBadge(state.generatedHtml);
    });

    elements.subtabReact.addEventListener('click', async () => {
        state.activeCodeTab = 'react';
        elements.subtabReact.className = 'px-2.5 py-1 rounded bg-indigo-600 text-white font-medium text-[11px] transition';
        elements.subtabHtml.className = 'px-2.5 py-1 rounded text-slate-400 hover:text-white font-medium text-[11px] transition';
        
        if (!state.generatedReactJsx && state.generatedHtml) {
            try {
                const res = await fetch('/api/export-react', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ html: state.generatedHtml })
                });
                if (res.ok) {
                    const data = await res.json();
                    state.generatedReactJsx = data.jsx;
                }
            } catch (e) {
                console.error(e);
            }
        }
        elements.rawCodeTextarea.value = state.generatedReactJsx || state.generatedHtml;
        updateCodeBadge(elements.rawCodeTextarea.value);
    });

    // Apply Live Code Changes button
    elements.btnApplyCodeChanges.addEventListener('click', () => {
        const editedCode = elements.rawCodeTextarea.value;
        if (state.activeCodeTab === 'html') {
            if (state.generatedHtml && state.generatedHtml !== editedCode) {
                state.history.push(state.generatedHtml);
                if (state.history.length > state.maxHistory) state.history.shift();
                if (elements.btnUndoRefine) elements.btnUndoRefine.disabled = false;
            }
            state.generatedHtml = editedCode;
            state.generatedReactJsx = ''; // reset cached JSX
            elements.liveFrame.srcdoc = editedCode;
            showToast('تغییرات با موفقیت روی نرم‌افزار زنده اعمال شد!', 'success');
        } else {
            showToast('ویرایش مستقیم کد روی تب HTML5 اعمال می‌شود.', 'info');
        }
    });

    // Toolbar Actions
    elements.btnCopyCode.addEventListener('click', () => {
        const textToCopy = elements.rawCodeTextarea.value || state.generatedHtml;
        if (!textToCopy) {
            showToast('کدی برای کپی وجود ندارد', 'error');
            return;
        }
        navigator.clipboard.writeText(textToCopy);
        showToast(state.activeCodeTab === 'react' ? 'کامپوننت React کپی شد!' : 'کدهای HTML کپی شد!', 'success');
    });

    elements.btnDownloadHtml.addEventListener('click', () => {
        if (!state.generatedHtml) {
            showToast('کدی برای دانلود وجود ندارد', 'error');
            return;
        }
        const isReact = state.activeCodeTab === 'react';
        const content = isReact ? (state.generatedReactJsx || state.generatedHtml) : state.generatedHtml;
        const filename = isReact ? 'LiveSketchApp.jsx' : 'live_sketch_app.html';
        const mimeType = isReact ? 'text/javascript' : 'text/html';

        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
        showToast(`فایل ${filename} با موفقیت دانلود شد`, 'success');
    });

    elements.btnOpenNewTab.addEventListener('click', () => {
        if (!state.generatedHtml) return;
        const newWindow = window.open();
        newWindow.document.write(state.generatedHtml);
        newWindow.document.close();
    });

    // Modals
    elements.btnOpenApiModal.addEventListener('click', () => elements.apiKeyModal.classList.remove('hidden'));
    elements.btnCloseApiModal.addEventListener('click', () => elements.apiKeyModal.classList.add('hidden'));
    elements.btnSaveApiKey.addEventListener('click', saveApiKey);

    elements.btnSampleGallery.addEventListener('click', () => elements.sampleGalleryModal.classList.remove('hidden'));
    elements.btnCloseGalleryModal.addEventListener('click', () => elements.sampleGalleryModal.classList.add('hidden'));

    // OpenCV Lightbox
    const openLightbox = () => {
        if (state.rawImageUrl && state.procImageUrl) {
            elements.lightboxRawImg.src = state.rawImageUrl;
            elements.lightboxProcImg.src = state.procImageUrl;
            elements.cvLightboxModal.classList.remove('hidden');
        }
    };
    elements.btnZoomRaw.addEventListener('click', openLightbox);
    elements.btnZoomProc.addEventListener('click', openLightbox);
    elements.btnCloseCvLightbox.addEventListener('click', () => elements.cvLightboxModal.classList.add('hidden'));

    // Camera Selector Switcher
    if (elements.cameraSelect) {
        elements.cameraSelect.addEventListener('change', async (e) => {
            state.selectedCameraId = e.target.value;
            await startWebcam(state.selectedCameraId);
        });
    }

    // Refinement Chat Controls
    if (elements.btnSendRefinement) {
        elements.btnSendRefinement.addEventListener('click', sendRefinement);
    }
    if (elements.refinePromptInput) {
        elements.refinePromptInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                sendRefinement();
            }
        });
    }
    if (elements.btnUndoRefine) {
        elements.btnUndoRefine.addEventListener('click', undoRefinement);
    }

    // Sample selection
    document.querySelectorAll('.sample-card').forEach(card => {
        card.addEventListener('click', async () => {
            const sampleName = card.getAttribute('data-sample');
            elements.sampleGalleryModal.classList.add('hidden');
            await loadAndConvertSample(sampleName);
        });
    });
}

function setActiveViewportBtn(activeBtn) {
    [elements.btnViewDesktop, elements.btnViewTablet, elements.btnViewMobile].forEach(btn => {
        btn.className = 'p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition';
    });
    activeBtn.className = 'p-1.5 rounded-md bg-slate-800 text-indigo-400 transition';
}

function handleFileSelected(e) {
    if (e.target.files && e.target.files[0]) {
        state.selectedFile = e.target.files[0];
        showUploadedPreview(state.selectedFile);
    }
}

function showUploadedPreview(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
        elements.uploadedImage.src = e.target.result;
        elements.dropZone.classList.add('hidden');
        elements.uploadPreviewWrapper.classList.remove('hidden');
    };
    reader.readAsDataURL(file);
}

// Convert Sketch to Code
async function convertCurrentSketch() {
    if (state.isProcessing) return;
    let imageBlob = null;
    
    if (state.currentInputMode === 'webcam') {
        if (!state.webcamStream) {
            showToast('لطفاً ابتدا دوربین را فعال کنید یا عکسی بارگذاری نمایید.', 'error');
            return;
        }
        if (elements.chkCountdown && elements.chkCountdown.checked) {
            await runCountdown(3);
        }
        elements.webcamContainer.classList.add('scanning-active');
        imageBlob = await captureWebcamFrame();
        elements.webcamContainer.classList.remove('scanning-active');
    } else {
        if (!state.selectedFile) {
            showToast('لطفاً ابتدا یک عکس انتخاب کنید.', 'error');
            return;
        }
        imageBlob = state.selectedFile;
    }

    if (!imageBlob) return;
    await sendImageToApi(imageBlob);
}

// API Call to Convert Image
async function sendImageToApi(imageBlob) {
    state.isProcessing = true;
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = 'تشخیص کادر با OpenCV و پردازش خطوط با Gemini Flash...';

    const formData = new FormData();
    formData.append('file', imageBlob, 'sketch.jpg');
    formData.append('instruction', elements.customPrompt.value.trim());

    try {
        const response = await fetch('/api/convert', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`خطای سرور: ${response.status}`);
        }

        const data = await response.json();
        
        state.rawImageUrl = data.raw_image_url;
        state.procImageUrl = data.processed_image_url;

        // Render generated HTML into Live Iframe
        renderApp(data.html);

        // Update OpenCV Inspection Drawer
        if (data.raw_image_url && data.processed_image_url) {
            elements.rawSnapshotThumb.src = data.raw_image_url;
            elements.processedSnapshotThumb.src = data.processed_image_url;
            elements.cvInspectionDrawer.classList.remove('hidden');
            const sharpnessText = data.sharpness_score !== undefined ? ` (شفافیت: ${data.sharpness_score})` : '';
            if (data.detected_paper) {
                elements.cvStatusBadge.textContent = 'کادر کاغذ شناسایی و تراز شد' + sharpnessText;
                elements.cvStatusBadge.className = 'text-[10px] bg-emerald-500/10 text-emerald-400 px-2 py-0.5 rounded border border-emerald-500/20';
            } else {
                elements.cvStatusBadge.textContent = 'کادر کامل پردازش شد' + sharpnessText;
                elements.cvStatusBadge.className = 'text-[10px] bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded border border-blue-500/20';
            }
        }

        if (data.is_blurry) {
            showToast(`⚠️ توجه: به نظر می‌رسد تصویر کمی تار است (شفافیت: ${data.sharpness_score}). برای کیفیت بالاتر دست خود را ثابت نگه دارید.`, 'info');
        } else {
            showToast(data.message || 'نرم‌افزار زنده با موفقیت رندر شد!', 'success');
        }

    } catch (err) {
        console.error('Conversion failed:', err);
        showToast('خطا در تبدیل تصویر: ' + err.message, 'error');
    } finally {
        state.isProcessing = false;
        elements.loadingOverlay.classList.add('hidden');
    }
}

// Iterative Code Refinement (Surgical Patching)
async function sendRefinement() {
    if (state.isProcessing) return;
    const instruction = elements.refinePromptInput.value.trim();
    if (!instruction) {
        showToast('لطفاً دستور اصلاحی خود را بنویسید (مثال: دکمه را فیروزه‌ای کن)', 'error');
        elements.refinePromptInput.focus();
        return;
    }
    if (!state.generatedHtml) {
        showToast('ابتدا باید یک اتود یا نمونه را رندر کنید تا امکان اصلاح وجود داشته باشد.', 'error');
        return;
    }

    state.isProcessing = true;
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = `در حال اعمال اصلاحات هوشمند: "${instruction.slice(0, 45)}..."`;
    elements.btnSendRefinement.disabled = true;

    try {
        const response = await fetch('/api/refine', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                current_html: state.generatedHtml,
                instruction: instruction
            })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `خطای سرور: ${response.status}`);
        }

        const data = await response.json();
        
        // Push current HTML to undo stack
        state.history.push(state.generatedHtml);
        if (state.history.length > state.maxHistory) {
            state.history.shift();
        }
        elements.btnUndoRefine.disabled = false;

        // Render refined HTML
        renderApp(data.html);
        elements.refinePromptInput.value = '';
        showToast(data.message || 'تغییرات با موفقیت روی کد اعمال شد!', 'success');

    } catch (err) {
        console.error('Refinement failed:', err);
        showToast('خطا در اصلاح کد: ' + err.message, 'error');
    } finally {
        state.isProcessing = false;
        elements.loadingOverlay.classList.add('hidden');
        elements.btnSendRefinement.disabled = false;
    }
}

function undoRefinement() {
    if (state.history.length === 0) {
        showToast('نسخه قبلی برای بازگردانی وجود ندارد.', 'info');
        return;
    }
    const previousHtml = state.history.pop();
    renderApp(previousHtml);
    if (state.history.length === 0) {
        elements.btnUndoRefine.disabled = true;
    }
    showToast('کد با موفقیت به نسخه قبلی بازگردانده شد (Undo).', 'info');
}

function updateCodeBadge(content) {
    const lines = content.split('\n').length;
    elements.codeLengthBadge.textContent = `${lines} خط کد`;
}

// Render HTML in live frame and code viewer
function renderApp(html) {
    state.generatedHtml = html;
    state.generatedReactJsx = ''; // reset cached JSX
    elements.liveFrame.srcdoc = html;
    
    if (state.activeCodeTab === 'html') {
        elements.rawCodeTextarea.value = html;
        updateCodeBadge(html);
    }
}

// Load default interactive app on startup
async function loadDefaultInitialApp() {
    try {
        const res = await fetch('/api/default-preview');
        if (res.ok) {
            const data = await res.json();
            renderApp(data.html);
        }
    } catch (e) {
        console.warn('Default preview load error:', e);
    }
}

// Load Sample Sketch and trigger conversion
async function loadAndConvertSample(sampleName) {
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = `بارگذاری اتود نمونه "${sampleName}" و تبدیل زنده...`;

    try {
        const res = await fetch(`/api/sample/${sampleName}`);
        if (!res.ok) throw new Error('نمونه یافت نشد');
        const data = await res.json();
        
        state.rawImageUrl = data.raw_image_url;
        state.procImageUrl = data.processed_image_url;

        renderApp(data.html);

        if (data.raw_image_url && data.processed_image_url) {
            elements.rawSnapshotThumb.src = data.raw_image_url;
            elements.processedSnapshotThumb.src = data.processed_image_url;
            elements.cvInspectionDrawer.classList.remove('hidden');
        }

        showToast(`اتود نمونه ${sampleName} به نرم‌افزار زنده تبدیل شد!`, 'success');
    } catch (e) {
        showToast('خطا در اجرای نمونه: ' + e.message, 'error');
    } finally {
        elements.loadingOverlay.classList.add('hidden');
    }
}

// Save API Key
async function saveApiKey() {
    const key = elements.inputApiKey.value.trim();
    if (!key) {
        showToast('لطفاً کلید API معتبر وارد کنید', 'error');
        return;
    }

    try {
        const res = await fetch('/api/save-key', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ api_key: key })
        });

        if (res.ok) {
            elements.apiKeyModal.classList.add('hidden');
            elements.apiKeyStatusText.textContent = 'جمینای ۲.۰ متصل شد';
            elements.apiKeyStatusText.classList.add('text-emerald-400');
            state.apiKeyConfigured = true;
            showToast('کلید API با موفقیت ذخیره و فعال شد!', 'success');
        } else {
            throw new Error('خطا در ذخیره کلید');
        }
    } catch (e) {
        showToast('خطا در ثبت کلید: ' + e.message, 'error');
    }
}
