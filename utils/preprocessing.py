
import io
import cv2
import numpy as np
from PIL import Image, ImageOps



def _order_points(pts: np.ndarray) -> np.ndarray:
    """Order 4 points: top-left, top-right, bottom-right, bottom-left."""
    s = pts.sum(axis=1)
    d = pts[:, 0] - pts[:, 1]
    return np.float32([pts[s.argmin()], pts[d.argmax()],
                       pts[s.argmax()], pts[d.argmin()]])


def _flatten_page(img: np.ndarray) -> np.ndarray:
    """Find the paper and warp it flat (fixes rotation + perspective).
    Returns the input unchanged if no clear page is found."""
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return img

    page = cv2.convexHull(max(contours, key=cv2.contourArea))
    if cv2.contourArea(page) < 0.3 * gray.size:
        return img

    peri = cv2.arcLength(page, True)
    for eps in (0.01, 0.02, 0.03, 0.05):
        quad = cv2.approxPolyDP(page, eps * peri, True)
        if len(quad) == 4:
            break
    else:
        return img  # not a 4-corner page: don't risk cropping it

    src = _order_points(quad.reshape(4, 2).astype(np.float32))
    tl, tr, br, bl = src
    w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    dst = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    matrix = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(img, matrix, (w, h), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def _fix_skew(img: np.ndarray, max_angle: float = 15) -> np.ndarray:
    """Fine-tune the tilt using long near-horizontal lines (table/text)."""
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 1800, threshold=100,
                            minLineLength=img.shape[1] // 4, maxLineGap=10)
    if lines is None:
        return img

    angles = [np.degrees(np.arctan2(y2 - y1, x2 - x1))
              for x1, y1, x2, y2 in lines.reshape(-1, 4)]
    angles = [a for a in angles if abs(a) <= max_angle]
    if not angles:
        return img

    angle = float(np.median(angles))
    if abs(angle) < 0.2:
        return img

    h, w = img.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    cos, sin = abs(matrix[0, 0]), abs(matrix[0, 1])
    new_w, new_h = int(h * sin + w * cos), int(h * cos + w * sin)
    matrix[0, 2] += (new_w - w) / 2
    matrix[1, 2] += (new_h - h) / 2
    return cv2.warpAffine(img, matrix, (new_w, new_h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def preprocess_image(image_bytes: bytes, max_size: int = 2000) -> bytes:
    """Prepare an invoice image before sending it to Gemini."""

    #This ensures the image is displayed in the correct direction before OCR processing
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes)))
    img = np.array(image.convert("RGB"))

    img = _fix_skew(_flatten_page(img))

    result = Image.fromarray(img)
    result.thumbnail((max_size, max_size), Image.Resampling.LANCZOS) # Resize image if it exceeds max_size


    output = io.BytesIO()
    result.save(output, format="PNG")
    return output.getvalue()
