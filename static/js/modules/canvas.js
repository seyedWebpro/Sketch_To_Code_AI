import { state, elements } from './state.js';
import { showToast } from './toast.js';

export function initDigitalCanvas() {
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
            y: (e.clientY - rect.top) * scaleY,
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

    document.querySelectorAll('.canvas-tool-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            state.canvas.tool = btn.getAttribute('data-tool');
            document.querySelectorAll('.canvas-tool-btn').forEach(b => {
                b.className = 'canvas-tool-btn p-1.5 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-white transition';
            });
            btn.className = 'canvas-tool-btn p-1.5 rounded-lg bg-indigo-600 text-white transition';
        });
    });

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

export function exportCanvasBlob() {
    if (!elements.sketchCanvas) return Promise.resolve(null);
    return new Promise((resolve) => {
        elements.sketchCanvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.95);
    });
}
