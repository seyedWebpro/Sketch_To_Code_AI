import cv2
import numpy as np
from typing import Tuple, Optional, Dict, Any
import io
from PIL import Image

def order_points(pts: np.ndarray) -> np.ndarray:
    """
    Orders 4 coordinate points in order:
    0: top-left, 1: top-right, 2: bottom-right, 3: bottom-left
    """
    rect = np.zeros((4, 2), dtype="float32")
    
    # top-left point has smallest sum, bottom-right has largest sum
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    
    # top-right has smallest diff (y - x), bottom-left has largest diff
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    
    return rect

def four_point_transform(image: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """
    Applies perspective transformation to obtain a top-down, flattened view
    of the detected paper rectangle. Falls back safely if coordinates are collinear or degenerate.
    """
    try:
        rect = order_points(pts)
        (tl, tr, br, bl) = rect
        
        # Compute width of new image
        widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        maxWidth = max(int(widthA), int(widthB))
        
        # Compute height of new image
        heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        maxHeight = max(int(heightA), int(heightB))
        
        # Ensure reasonable minimum dimensions and avoid division by zero
        maxWidth = max(maxWidth, 300)
        maxHeight = max(maxHeight, 300)
        
        # Destination points for top-down view
        dst = np.array([
            [0, 0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight - 1],
            [0, maxHeight - 1]
        ], dtype="float32")
        
        # Compute perspective transform matrix and warp image
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight), flags=cv2.INTER_CUBIC)
        return warped
    except Exception:
        # Fall back to original image if transform matrix is singular or invalid
        return image

def detect_paper_contour(image: np.ndarray) -> Optional[np.ndarray]:
    """
    Detects the 4-point quadrilateral contour representing the sheet of paper
    in the camera view, with border padding for edge-touching paper detection.
    """
    orig_h, orig_w = image.shape[:2]
    if orig_h < 20 or orig_w < 20:
        return None
        
    # Scale down for faster and more consistent edge detection
    target_width = 800.0
    scale = target_width / max(orig_w, 1)
    new_w = int(orig_w * scale)
    new_h = int(orig_h * scale)
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    # Add border padding so papers touching the edge can still be closed as contours
    pad = 12
    bordered = cv2.copyMakeBorder(resized, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=[0, 0, 0])
    
    # Convert to grayscale
    gray = cv2.cvtColor(bordered, cv2.COLOR_BGR2GRAY)
    
    # Bilateral filter to smooth flat paper texture while preserving sharp pencil/marker lines
    blurred = cv2.bilateralFilter(gray, 7, 50, 50)
    
    # Multi-threshold Canny edge detection
    edged = cv2.Canny(blurred, 30, 140)
    
    # Dilate edges slightly to close small gaps in the paper boundary
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    dilated = cv2.dilate(edged, kernel, iterations=1)
    
    # Find contours
    contours, _ = cv2.findContours(dilated, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    # Sort contours by area descending
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:8]
    
    total_area = (new_w + 2 * pad) * (new_h + 2 * pad)
    
    for c in contours:
        area = cv2.contourArea(c)
        # Paper must occupy at least 12% of the frame
        if area < (total_area * 0.12):
            continue
            
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.025 * peri, True)
        
        # Check if it has 4 points and is convex (no self-intersection)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            pts = approx.reshape(4, 2).astype("float32")
            # Subtract padding
            pts[:, 0] -= pad
            pts[:, 1] -= pad
            
            # Check aspect ratio
            rect = order_points(pts)
            w = np.linalg.norm(rect[1] - rect[0])
            h = np.linalg.norm(rect[3] - rect[0])
            aspect_ratio = w / max(h, 1.0)
            if 0.25 <= aspect_ratio <= 4.0:
                # Scale coordinates back to original image size
                pts = pts / scale
                # Clip to original image boundaries
                pts[:, 0] = np.clip(pts[:, 0], 0, orig_w - 1)
                pts[:, 1] = np.clip(pts[:, 1], 0, orig_h - 1)
                return pts
                
    return None

def compute_image_sharpness(image: np.ndarray) -> float:
    """
    Computes image sharpness using the variance of the Laplacian operator.
    Higher value means sharper edges.
    - < 70.0: Blurry (motion blur / out of focus)
    - >= 70.0: Sharp and clear for OCR and Vision models
    """
    if len(image.shape) == 3:
        if image.shape[2] == 4:
            gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
        else:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
        
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    if np.isnan(variance) or np.isinf(variance):
        return 0.0
    return float(variance)

def remove_shadows_and_enhance(image: np.ndarray) -> np.ndarray:
    """
    Applies morphological background division to eliminate hand/phone shadows,
    followed by CLAHE for maximum marker clarity. Handles all channel configurations and small images.
    """
    # Normalize input image to 3-channel BGR
    if len(image.shape) == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.shape[2] == 4:
        image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
        
    h, w = image.shape[:2]
    if h < 5 or w < 5:
        return image

    # Convert BGR to LAB
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    # Estimate background illumination with adaptive morphological closing
    kw = min(21, max(3, (w // 8) * 2 + 1))
    kh = min(21, max(3, (h // 8) * 2 + 1))
    bg_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh))
    bg_l = cv2.morphologyEx(l, cv2.MORPH_CLOSE, bg_kernel)
    
    # Divide L by background to flatten illumination
    divided_l = cv2.divide(l, bg_l, scale=255)
    
    # Apply CLAHE to divided L-channel with adaptive grid size
    grid_w = max(1, min(8, w // 4))
    grid_h = max(1, min(8, h // 4))
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(grid_w, grid_h))
    cl = clahe.apply(divided_l)
    
    # Merge channels back
    limg = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    
    # Gentle unsharp mask to clarify pencil and pen handwriting
    gaussian = cv2.GaussianBlur(enhanced, (0, 0), 2.0)
    sharpened = cv2.addWeighted(enhanced, 1.35, gaussian, -0.35, 0)
    
    return sharpened

def process_sketch_pipeline(image_bytes: bytes, input_mode: str = "paper") -> Dict[str, Any]:
    """
    End-to-end processing pipeline:
    1. Decodes raw bytes to OpenCV image (supports PNG, JPG, WEBP, RGBA).
    2. If input_mode == "digital" (Canvas, Paint, Figma, Screenshot):
       - Skips perspective warp and shadow removal for maximum speed and crispness.
    3. Otherwise ("paper" / "auto"):
       - Detects paper borders with edge-padding.
       - Flattens perspective if corners are found.
       - Eliminates shadows with morphological division and CLAHE.
    4. Returns processed image bytes and diagnostic metadata.
    """
    # Convert bytes to numpy array
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        raise ValueError("Could not decode image from provided bytes.")
        
    orig_h, orig_w = image.shape[:2]

    if input_mode == "digital":
        sharpness_score = compute_image_sharpness(image)
        success, buffer = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 96])
        if not success:
            raise RuntimeError("Failed to encode digital image to JPEG.")
        return {
            "processed_bytes": buffer.tobytes(),
            "detected_paper": False,
            "mode": "digital",
            "sharpness_score": round(sharpness_score, 1),
            "is_blurry": False,
            "original_shape": {"width": orig_w, "height": orig_h},
            "processed_shape": {"width": orig_w, "height": orig_h}
        }
        
    # Detect paper
    paper_pts = detect_paper_contour(image)
    detected_paper = paper_pts is not None
    
    if detected_paper:
        warped = four_point_transform(image, paper_pts)
    else:
        # If no strict 4-point paper is found, keep original image
        warped = image
        
    # Measure frame sharpness to prevent motion-blurred captures
    sharpness_score = compute_image_sharpness(warped)
    is_blurry = sharpness_score < 70.0

    # Apply shadow elimination and contrast enhancement
    processed = remove_shadows_and_enhance(warped)
    
    # Encode processed image to JPEG
    success, buffer = cv2.imencode(".jpg", processed, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
    if not success:
        raise RuntimeError("Failed to encode processed image to JPEG.")
        
    proc_h, proc_w = processed.shape[:2]
    
    return {
        "processed_bytes": buffer.tobytes(),
        "detected_paper": detected_paper,
        "mode": "paper",
        "sharpness_score": round(sharpness_score, 1),
        "is_blurry": is_blurry,
        "original_shape": {"width": orig_w, "height": orig_h},
        "processed_shape": {"width": proc_w, "height": proc_h}
    }
