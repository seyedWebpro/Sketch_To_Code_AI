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
    of the detected paper rectangle.
    """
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
    
    # Ensure reasonable minimum dimensions
    maxWidth = max(maxWidth, 400)
    maxHeight = max(maxHeight, 400)
    
    # Destination points for top-down view
    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]
    ], dtype="float32")
    
    # Compute perspective transform matrix and warp image
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped

def detect_paper_contour(image: np.ndarray) -> Optional[np.ndarray]:
    """
    Detects the 4-point quadrilateral contour representing the sheet of paper
    in the camera view.
    """
    orig_h, orig_w = image.shape[:2]
    total_area = orig_h * orig_w
    
    # Scale down for faster and more consistent edge detection
    target_width = 800.0
    scale = target_width / max(orig_w, 1)
    new_w = int(orig_w * scale)
    new_h = int(orig_h * scale)
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    # Convert to grayscale
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    
    # Blur to remove noise while keeping edges
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Multi-pass edge detection: first Canny, then adaptive threshold if needed
    edged = cv2.Canny(blurred, 50, 150)
    
    # Dilate edges slightly to close gaps
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    dilated = cv2.dilate(edged, kernel, iterations=1)
    
    # Find contours
    contours, _ = cv2.findContours(dilated, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    # Sort contours by area descending
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    
    for c in contours:
        area = cv2.contourArea(c)
        # Paper must occupy at least 15% of the total frame
        if area < (new_w * new_h * 0.15):
            continue
            
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        
        # If the contour has 4 points, we found the paper!
        if len(approx) == 4:
            # Scale coordinates back to original image size
            pts = approx.reshape(4, 2).astype("float32") / scale
            return pts
            
    return None

def apply_clahe_enhancement(image: np.ndarray) -> np.ndarray:
    """
    Enhances contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
    to eliminate shadows and make marker/pencil strokes crisp.
    """
    # Convert BGR to LAB color space
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    
    # Apply CLAHE to L-channel (luminance)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    
    # Merge channels back
    limg = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    
    # Slight sharpening kernel to clarify handwritten text and symbols
    kernel = np.array([
        [0, -0.5, 0],
        [-0.5, 3.0, -0.5],
        [0, -0.5, 0]
    ], dtype=np.float32)
    sharpened = cv2.filter2D(enhanced, -1, kernel)
    return sharpened

def process_sketch_pipeline(image_bytes: bytes) -> Dict[str, Any]:
    """
    End-to-end processing pipeline:
    1. Decodes raw bytes to OpenCV image.
    2. Detects paper borders.
    3. Flattens perspective if corners are found.
    4. Applies contrast enhancement and shadow removal.
    5. Returns processed image bytes and diagnostic metadata.
    """
    # Convert bytes to numpy array
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        raise ValueError("Could not decode image from provided bytes.")
        
    orig_h, orig_w = image.shape[:2]
    
    # Detect paper
    paper_pts = detect_paper_contour(image)
    detected_paper = paper_pts is not None
    
    if detected_paper:
        warped = four_point_transform(image, paper_pts)
    else:
        # If no strict 4-point paper is found, keep original image
        warped = image
        
    # Apply CLAHE enhancement to make marker lines crisp
    processed = apply_clahe_enhancement(warped)
    
    # Encode processed image to JPEG
    success, buffer = cv2.imencode(".jpg", processed, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not success:
        raise RuntimeError("Failed to encode processed image to JPEG.")
        
    proc_h, proc_w = processed.shape[:2]
    
    return {
        "processed_bytes": buffer.tobytes(),
        "detected_paper": detected_paper,
        "original_shape": {"width": orig_w, "height": orig_h},
        "processed_shape": {"width": proc_w, "height": proc_h}
    }
