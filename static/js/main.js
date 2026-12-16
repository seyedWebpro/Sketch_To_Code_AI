/**
 * Sketch to Live Code AI - Modular Client Orchestrator v2.2
 */
import { state, elements } from './modules/state.js';
import { showToast } from './modules/toast.js';
import { readSseStream } from './modules/sse.js';
import { startWebcam, runCountdown, captureWebcamFrame, clearContourOverlay } from './modules/webcam.js';
import { initDigitalCanvas, exportCanvasBlob } from './modules/canvas.js';

// Expose state for E2E regression checks and debugging
window.state = state;

// Initialize Application
document.addEventListener('DOMContentLoaded', async () => {
    initDigitalCanvas();
    setupEventListeners();
    await checkApiStatus();
    startWebcam();
    loadDefaultInitialApp();
});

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
        clearContourOverlay();
        elements.btnConvertText.textContent = 'تبدیل تصویر بارگذاری‌شده به نرم‌افزار زنده';
    } else {
        clearContourOverlay();
        elements.btnConvertText.textContent = 'تبدیل نقاشی دیجیتال به نرم‌افزار زنده';
    }
}

// Initialize In-Browser Digital Drawing Canvas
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

function updateCvInspectionDrawer(cvData) {
    state.rawImageUrl = cvData.raw_image_url;
    state.procImageUrl = cvData.processed_image_url;

    if (cvData.raw_image_url && cvData.processed_image_url) {
        elements.rawSnapshotThumb.src = cvData.raw_image_url;
        elements.processedSnapshotThumb.src = cvData.processed_image_url;
        elements.cvInspectionDrawer.classList.remove('hidden');
        const sharpnessText = cvData.sharpness_score !== undefined ? ` (شفافیت: ${cvData.sharpness_score})` : '';
        if (cvData.mode === 'digital') {
            elements.cvStatusBadge.textContent = 'حالت دیجیتال تمیز (پردازش سریع)' + sharpnessText;
            elements.cvStatusBadge.className = 'text-[10px] bg-indigo-500/10 text-indigo-400 px-2 py-0.5 rounded border border-indigo-500/20';
        } else if (cvData.detected_paper) {
            elements.cvStatusBadge.textContent = 'کادر کاغذ شناسایی و تراز شد' + sharpnessText;
            elements.cvStatusBadge.className = 'text-[10px] bg-emerald-500/10 text-emerald-400 px-2 py-0.5 rounded border border-emerald-500/20';
        } else {
            elements.cvStatusBadge.textContent = 'کادر کامل پردازش شد' + sharpnessText;
            elements.cvStatusBadge.className = 'text-[10px] bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded border border-blue-500/20';
        }
    }
}

// API Call to Convert Image (SSE Streaming)
async function sendImageToApi(imageBlob, mode = 'paper') {
    state.isProcessing = true;
    elements.loadingOverlay.classList.remove('hidden');
    elements.loadingStatusText.textContent = mode === 'digital'
        ? 'پردازش سریع تصویر دیجیتال و اتصال به استریم جمینای...'
        : 'تشخیص کادر با OpenCV و اتصال به استریم جمینای...';

    const formData = new FormData();
    formData.append('file', imageBlob, 'sketch.jpg');
    formData.append('instruction', elements.customPrompt.value.trim());
    formData.append('mode', mode);

    try {
        const response = await fetch('/api/convert/stream', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.detail || `خطای سرور: ${response.status}`);
        }

        let cvMeta = null;
        let finalData = null;

        await readSseStream(response, (event) => {
            if (event.type === 'cv') {
                cvMeta = event;
                updateCvInspectionDrawer(event);
                elements.loadingStatusText.textContent = 'در حال دریافت استریم کد از جمینای...';
            } else if (event.type === 'chunk') {
                elements.loadingStatusText.textContent = `در حال دریافت زنده کد... (${event.chars} کاراکتر)`;
            } else if (event.type === 'done') {
                finalData = event;
            }
        });

        if (!finalData || !finalData.html) {
            throw new Error('پاسخی از استریم سرور دریافت نشد.');
        }

        renderApp(finalData.html);

        if (cvMeta && cvMeta.is_blurry) {
            showToast(`⚠️ توجه: به نظر می‌رسد تصویر کمی تار است (شفافیت: ${cvMeta.sharpness_score}). برای کیفیت بالاتر دست خود را ثابت نگه دارید.`, 'info');
        } else {
            showToast(finalData.message || 'نرم‌افزار زنده با موفقیت رندر شد!', 'success');
        }

    } catch (err) {
        console.error('Conversion failed:', err);
        showToast('خطا در تبدیل تصویر: ' + err.message, 'error');
    } finally {
        state.isProcessing = false;
        elements.loadingOverlay.classList.add('hidden');
    }
}

// Iterative Code Refinement (SSE Streaming Surgical Patching)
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
        const response = await fetch('/api/refine/stream', {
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

        let finalData = null;
        await readSseStream(response, (event) => {
            if (event.type === 'chunk') {
                elements.loadingStatusText.textContent = `در حال دریافت اصلاحات... (${event.chars} کاراکتر)`;
            } else if (event.type === 'done') {
                finalData = event;
            }
        });

        if (!finalData || !finalData.html) {
            throw new Error('پاسخی از استریم اصلاح کد دریافت نشد.');
        }

        // Push current HTML to undo stack
        state.history.push(state.generatedHtml);
        if (state.history.length > state.maxHistory) {
            state.history.shift();
        }
        elements.btnUndoRefine.disabled = false;

        // Render refined HTML
        renderApp(finalData.html);
        elements.refinePromptInput.value = '';
        showToast(finalData.message || 'تغییرات با موفقیت روی کد اعمال شد!', 'success');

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
