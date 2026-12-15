/**
 * Sketch to Live Code AI - Client Controller v2.1
 */

// Application State
const state = {
    webcamStream: null,
    currentInputMode: 'webcam', // 'webcam' | 'upload' | 'canvas'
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
    procImageUrl: '',
    canvas: {
        tool: 'pen', // 'pen' | 'rect' | 'circle' | 'imageBox' | 'line' | 'eraser'
        color: '#0f172a',
        lineWidth: 4,
        isDrawing: false,
        startX: 0,
        startY: 0,
        snapshot: null,
        undoStack: [],
        maxUndo: 25
    }
};

// DOM Elements
const elements = {
    webcamVideo: document.getElementById('webcamVideo'),
    webcamContainer: document.getElementById('webcamContainer'),
    uploadContainer: document.getElementById('uploadContainer'),
    canvasContainer: document.getElementById('canvasContainer'),
    cameraControlsBar: document.getElementById('cameraControlsBar'),
    cameraOffline: document.getElementById('cameraOffline'),
    btnStartCamera: document.getElementById('btnStartCamera'),
    cameraSelect: document.getElementById('cameraSelect'),
    chkCountdown: document.getElementById('chkCountdown'),
    countdownOverlay: document.getElementById('countdownOverlay'),
    countdownNumber: document.getElementById('countdownNumber'),
    tabWebcam: document.getElementById('tabWebcam'),
    tabUpload: document.getElementById('tabUpload'),
    tabCanvas: document.getElementById('tabCanvas'),
    dropZone: document.getElementById('dropZone'),
    fileInput: document.getElementById('fileInput'),
    uploadedImage: document.getElementById('uploadedImage'),
    uploadPreviewWrapper: document.getElementById('uploadPreviewWrapper'),
    btnClearUpload: document.getElementById('btnClearUpload'),
    chkDigitalCleanMode: document.getElementById('chkDigitalCleanMode'),
    sketchCanvas: document.getElementById('sketchCanvas'),
    canvasStrokeWidth: document.getElementById('canvasStrokeWidth'),
    btnCanvasUndo: document.getElementById('btnCanvasUndo'),
    btnCanvasClear: document.getElementById('btnCanvasClear'),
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
    initDigitalCanvas();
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
                elements.apiKeyStatusText.classList.remove('text-emerald-400');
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

// Switch Input Mode ('webcam' | 'upload' | 'canvas')
function switchInputMode(mode) {
    state.currentInputMode = mode;
    const activeTabCls = 'flex-1 py-2 text-xs font-semibold rounded-lg bg-indigo-600 text-white flex items-center justify-center gap-1.5 transition shadow-sm';
    const inactiveTabCls = 'flex-1 py-2 text-xs font-semibold rounded-lg text-slate-400 hover:text-slate-200 flex items-center justify-center gap-1.5 transition';

    elements.tabWebcam.className = mode === 'webcam' ? activeTabCls : inactiveTabCls;
    elements.tabUpload.className = mode === 'upload' ? activeTabCls : inactiveTabCls;
    if (elements.tabCanvas) {
        elements.tabCanvas.className = mode === 'canvas' ? activeTabCls : inactiveTabCls;
    }

    elements.webcamContainer.classList.toggle('hidden', mode !== 'webcam');
    if (elements.cameraControlsBar) {
        elements.cameraControlsBar.classList.toggle('hidden', mode !== 'webcam');
    }
    elements.uploadContainer.classList.toggle('hidden', mode !== 'upload');
    if (elements.canvasContainer) {
        elements.canvasContainer.classList.toggle('hidden', mode !== 'canvas');
    }

    if (mode === 'webcam') {
        elements.btnConvertText.textContent = 'ثبت عکس و تبدیل به نرم‌افزار زنده (کلید Space)';
        if (!state.webcamStream) startWebcam();
    } else if (mode === 'upload') {
        elements.btnConvertText.textContent = 'تبدیل تصویر بارگذاری‌شده به نرم‌افزار زنده';
    } else {
        elements.btnConvertText.textContent = 'تبدیل نقاشی دیجیتال به نرم‌افزار زنده';
    }
}

// Initialize In-Browser Digital Drawing Canvas
function initDigitalCanvas() {
    const canvas = elements.sketchCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const fillWhiteBackground = () => {
        ctx.save();
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.restore();
    };

    const pushUndo = () => {
        state.canvas.undoStack.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
        if (state.canvas.undoStack.length > state.canvas.maxUndo) {
            state.canvas.undoStack.shift();
        }
    };

    fillWhiteBackground();
    pushUndo();

    const getCanvasCoords = (e) => {
        const rect = canvas.getBoundingClientRect();
        const scaleX = canvas.width / Math.max(rect.width, 1);
        const scaleY = canvas.height / Math.max(rect.height, 1);
        return {
            x: (e.clientX - rect.left) * scaleX,
            y: (e.clientY - rect.top) * scaleY
        };
    };

    const drawShape = (x, y) => {
        const { tool, color, lineWidth, startX, startY } = state.canvas;
        ctx.strokeStyle = tool === 'eraser' ? '#ffffff' : color;
        ctx.lineWidth = tool === 'eraser' ? lineWidth * 4 : lineWidth;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';

        if (tool === 'rect' || tool === 'imageBox') {
            const w = x - startX;
            const h = y - startY;
            ctx.strokeRect(startX, startY, w, h);
            if (tool === 'imageBox') {
                ctx.beginPath();
                ctx.moveTo(startX, startY);
                ctx.lineTo(x, y);
                ctx.moveTo(x, startY);
                ctx.lineTo(startX, y);
                ctx.stroke();
            }
        } else if (tool === 'circle') {
            const radius = Math.hypot(x - startX, y - startY);
            ctx.beginPath();
            ctx.arc(startX, startY, radius, 0, Math.PI * 2);
            ctx.stroke();
        } else if (tool === 'line') {
            ctx.beginPath();
            ctx.moveTo(startX, startY);
            ctx.lineTo(x, y);
            ctx.stroke();
        }
    };

    canvas.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        canvas.setPointerCapture(e.pointerId);
        const { x, y } = getCanvasCoords(e);
        state.canvas.isDrawing = true;
        state.canvas.startX = x;
        state.canvas.startY = y;
        state.canvas.snapshot = ctx.getImageData(0, 0, canvas.width, canvas.height);

        if (state.canvas.tool === 'pen' || state.canvas.tool === 'eraser') {
            ctx.beginPath();
            ctx.moveTo(x, y);
        }
    });

    canvas.addEventListener('pointermove', (e) => {
        if (!state.canvas.isDrawing) return;
        const { x, y } = getCanvasCoords(e);
        const { tool, color, lineWidth } = state.canvas;

        if (tool === 'pen' || tool === 'eraser') {
            ctx.strokeStyle = tool === 'eraser' ? '#ffffff' : color;
            ctx.lineWidth = tool === 'eraser' ? lineWidth * 4 : lineWidth;
            ctx.lineCap = 'round';
            ctx.lineJoin = 'round';
            ctx.lineTo(x, y);
            ctx.stroke();
        } else {
            if (state.canvas.snapshot) {
                ctx.putImageData(state.canvas.snapshot, 0, 0);
            }
            drawShape(x, y);
        }
    });

    const stopDrawing = (e) => {
        if (!state.canvas.isDrawing) return;
        state.canvas.isDrawing = false;
        if (state.canvas.tool !== 'pen' && state.canvas.tool !== 'eraser' && e.clientX !== undefined) {
            const { x, y } = getCanvasCoords(e);
            if (state.canvas.snapshot) {
                ctx.putImageData(state.canvas.snapshot, 0, 0);
            }
            drawShape(x, y);
        }
        ctx.closePath();
        pushUndo();
    };

    canvas.addEventListener('pointerup', stopDrawing);
    canvas.addEventListener('pointercancel', stopDrawing);

    // Tool Buttons
    document.querySelectorAll('.canvas-tool-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            state.canvas.tool = btn.getAttribute('data-tool');
            document.querySelectorAll('.canvas-tool-btn').forEach(b => {
                b.className = 'canvas-tool-btn p-1.5 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-white transition';
            });
            btn.className = 'canvas-tool-btn p-1.5 rounded-lg bg-indigo-600 text-white transition';
        });
    });

    // Color Swatches
    document.querySelectorAll('.canvas-color-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            state.canvas.color = btn.getAttribute('data-color');
            document.querySelectorAll('.canvas-color-btn').forEach(b => {
                b.classList.remove('ring-2', 'ring-indigo-400', 'ring-offset-1', 'ring-offset-slate-950');
            });
            btn.classList.add('ring-2', 'ring-indigo-400', 'ring-offset-1', 'ring-offset-slate-950');
        });
    });

    if (elements.canvasStrokeWidth) {
        elements.canvasStrokeWidth.addEventListener('change', (e) => {
            state.canvas.lineWidth = parseInt(e.target.value, 10) || 4;
        });
    }

    if (elements.btnCanvasUndo) {
        elements.btnCanvasUndo.addEventListener('click', () => {
            if (state.canvas.undoStack.length > 1) {
                state.canvas.undoStack.pop();
                const prev = state.canvas.undoStack[state.canvas.undoStack.length - 1];
                ctx.putImageData(prev, 0, 0);
            }
        });
    }

    if (elements.btnCanvasClear) {
        elements.btnCanvasClear.addEventListener('click', () => {
            fillWhiteBackground();
            pushUndo();
            showToast('بوم طراحی پاک شد.', 'info');
        });
    }
}

function exportCanvasBlob() {
    if (!elements.sketchCanvas) return Promise.resolve(null);
    return new Promise((resolve) => {
        elements.sketchCanvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.95);
    });
}

// Setup Event Listeners
function setupEventListeners() {
    // Mode Switcher (Webcam vs Upload vs Digital Canvas)
    elements.tabWebcam.addEventListener('click', () => switchInputMode('webcam'));
    elements.tabUpload.addEventListener('click', () => switchInputMode('upload'));
    if (elements.tabCanvas) {
        elements.tabCanvas.addEventListener('click', () => switchInputMode('canvas'));
    }

    // Global Clipboard Paste (Ctrl+V / Cmd+V) for Screenshots, Paint & Figma
    document.addEventListener('paste', (e) => {
        const items = e.clipboardData && e.clipboardData.items;
        if (!items) return;
        for (const item of items) {
            if (item.type && item.type.startsWith('image/')) {
                const file = item.getAsFile();
                if (file) {
                    e.preventDefault();
                    state.selectedFile = file;
                    switchInputMode('upload');
                    if (elements.chkDigitalCleanMode) {
                        elements.chkDigitalCleanMode.checked = true;
                    }
                    showUploadedPreview(file);
                    showToast('تصویر از کلیپ‌بورد دریافت شد (حالت دیجیتال تمیز فعال است)!', 'success');
                    break;
                }
            }
        }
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
    const isAnyModalOpen = () => (
        !elements.apiKeyModal.classList.contains('hidden') ||
        !elements.sampleGalleryModal.classList.contains('hidden') ||
        !elements.cvLightboxModal.classList.contains('hidden')
    );

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            elements.apiKeyModal.classList.add('hidden');
            elements.sampleGalleryModal.classList.add('hidden');
            elements.cvLightboxModal.classList.add('hidden');
            return;
        }
        if (isAnyModalOpen()) return;

        const tag = e.target && e.target.tagName ? e.target.tagName.toUpperCase() : '';
        if (e.code === 'Space' && !['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON', 'A'].includes(tag)) {
            e.preventDefault();
            if (!state.isProcessing) {
                convertCurrentSketch();
            }
        } else if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            if (!state.isProcessing) {
                convertCurrentSketch();
            }
        }
    });

    // Capture & Convert Button
    elements.btnCaptureAndConvert.addEventListener('click', convertCurrentSketch);

    // Viewport Switcher
    elements.btnViewDesktop.addEventListener('click', () => {
        elements.frameWrapper.className = 'w-full h-[400px] lg:h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-desktop';
        setActiveViewportBtn(elements.btnViewDesktop);
    });
    elements.btnViewTablet.addEventListener('click', () => {
        elements.frameWrapper.className = 'h-[400px] lg:h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-tablet';
        setActiveViewportBtn(elements.btnViewTablet);
    });
    elements.btnViewMobile.addEventListener('click', () => {
        elements.frameWrapper.className = 'h-[400px] lg:h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 border border-slate-800 viewport-mobile';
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
        if (!newWindow) {
            showToast('پنجره بازشو توسط مرورگر مسدود شد. لطفاً Pop-up را مجاز کنید.', 'error');
            return;
        }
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
    let mode = 'paper';
    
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
    } else if (state.currentInputMode === 'canvas') {
        imageBlob = await exportCanvasBlob();
        mode = 'digital';
    } else {
        if (!state.selectedFile) {
            showToast('لطفاً ابتدا یک عکس انتخاب کنید یا با Ctrl+V بچسبانید.', 'error');
            return;
        }
        imageBlob = state.selectedFile;
        if (elements.chkDigitalCleanMode && elements.chkDigitalCleanMode.checked) {
            mode = 'digital';
        }
    }

    if (!imageBlob) return;
    await sendImageToApi(imageBlob, mode);
}

// API Call to Convert Image
async function sendImageToApi(imageBlob, mode = 'paper') {
    state.isProcessing = true;
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = mode === 'digital'
        ? 'پردازش سریع تصویر دیجیتال و تولید کد با Gemini Flash...'
        : 'تشخیص کادر با OpenCV و پردازش خطوط با Gemini Flash...';

    const formData = new FormData();
    formData.append('file', imageBlob, 'sketch.jpg');
    formData.append('instruction', elements.customPrompt.value.trim());
    formData.append('mode', mode);

    try {
        const response = await fetch('/api/convert', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `خطای سرور: ${response.status}`);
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
            if (data.mode === 'digital') {
                elements.cvStatusBadge.textContent = 'حالت دیجیتال تمیز (پردازش سریع)' + sharpnessText;
                elements.cvStatusBadge.className = 'text-[10px] bg-indigo-500/10 text-indigo-400 px-2 py-0.5 rounded border border-indigo-500/20';
            } else if (data.detected_paper) {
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
async function renderApp(html) {
    state.generatedHtml = html;
    state.generatedReactJsx = ''; // reset cached JSX
    elements.liveFrame.srcdoc = html;
    
    if (state.activeCodeTab === 'html') {
        elements.rawCodeTextarea.value = html;
        updateCodeBadge(html);
    } else if (state.activeCodeTab === 'react' && html) {
        try {
            const res = await fetch('/api/export-react', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ html })
            });
            if (res.ok) {
                const data = await res.json();
                state.generatedReactJsx = data.jsx;
                elements.rawCodeTextarea.value = data.jsx;
                updateCodeBadge(data.jsx);
            }
        } catch (e) {
            console.error('React JSX sync failed:', e);
        }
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
    if (state.isProcessing) return;
    state.isProcessing = true;
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = `بارگذاری اتود نمونه "${sampleName}" و تبدیل زنده...`;

    try {
        const res = await fetch(`/api/sample/${sampleName}`);
        if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'نمونه یافت نشد');
        }
        const data = await res.json();
        
        state.rawImageUrl = data.raw_image_url;
        state.procImageUrl = data.processed_image_url;

        await renderApp(data.html);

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

        showToast(`اتود نمونه ${sampleName} به نرم‌افزار زنده تبدیل شد!`, 'success');
    } catch (e) {
        showToast('خطا در اجرای نمونه: ' + e.message, 'error');
    } finally {
        state.isProcessing = false;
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
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || 'خطا در ذخیره کلید');
        }
    } catch (e) {
        showToast('خطا در ثبت کلید: ' + e.message, 'error');
    }
}
