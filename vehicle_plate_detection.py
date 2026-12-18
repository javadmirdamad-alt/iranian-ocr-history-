import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont
import os
import json
from tkinter import Tk, filedialog, messagebox

# Constants for paths
PLATE_DETECTOR_PATH = "yolov8l/weights/plateModel.pt"
CHAR_DETECTOR_PATH = "yolov8l/weights/charModel.pt"
FONT_PATH = "fonts/XBijanBold.ttf"
CLASSES_PATH = "classes.txt"
CONFIG_PATH = "model_config.json"

def choose_model_files():
    """Let the user choose the plate detector and OCR/character model (.pt)."""
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    messagebox.showinfo(
        "انتخاب مدل‌ها",
        "ابتدا مدل تشخیص محدوده پلاک (Plate Detector) و سپس مدل تشخیص حروف (OCR / Character) را انتخاب کنید."
    )

    config = {}
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                config = json.load(f)
        except Exception:
            config = {}

    plate_path = filedialog.askopenfilename(
        title="انتخاب مدل تشخیص پلاک",
        initialdir=os.path.dirname(config.get("plate_model", "")) or os.getcwd(),
        filetypes=[("YOLO model", "*.pt"), ("All files", "*.*")]
    )
    if not plate_path:
        root.destroy()
        raise SystemExit("مدل تشخیص پلاک انتخاب نشد؛ برنامه متوقف شد.")

    char_path = filedialog.askopenfilename(
        title="انتخاب مدل OCR / تشخیص حروف",
        initialdir=os.path.dirname(config.get("char_model", "")) or os.getcwd(),
        filetypes=[("YOLO model", "*.pt"), ("All files", "*.*")]
    )
    if not char_path:
        root.destroy()
        raise SystemExit("مدل OCR انتخاب نشد؛ برنامه متوقف شد.")

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({"plate_model": plate_path, "char_model": char_path}, f, ensure_ascii=False, indent=2)
    root.destroy()
    return plate_path, char_path

def load_classes(file_path: str) -> list:
    """Load character classes from a file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Classes file not found: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f.readlines() if line.strip()]

def normalize_plate_text(text: str) -> str:
    """Normalize plate text: convert Persian/Arabic digits to English and standardize similar characters."""
    if not isinstance(text, str):
        return text

    # Convert Persian and Arabic digits to English
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))

    # Remove spaces
    text = text.strip().replace(" ", "")

    # Standardize similar characters
    replacements = {"ي": "ی", "ك": "ک", "ه‍": "ه", "ھ": "ه"}
    for k, v in replacements.items():
        text = text.replace(k, v)

    return text

def validate_plate(plate_text: str, classes: list) -> bool:
    """
    Validate plate format: 2 digits + 1 letter from classes + 5 digits.
    
    Args:
        plate_text: Raw plate text.
        classes: List of allowed characters for the plate.
    
    Returns:
        bool: True if the plate is valid, False otherwise.
    """
    plate_text = normalize_plate_text(plate_text)

    if len(plate_text) != 8:
        return False

    first_two = plate_text[0:2]  # First two digits
    letter = plate_text[2]       # Third character (plate type)
    last_five = plate_text[3:]   # Last five digits

    return (first_two.isdigit() and 
            letter in classes and 
            last_five.isdigit())

def format_plate_text(plate_text: str) -> str:
    """Format plate text: separate last two digits with a space."""
    if len(plate_text) > 2:
        return plate_text[:-2] + "  " + plate_text[-2:]
    return plate_text

def draw_plate_box(img: np.ndarray, plate_text: str, bbox: tuple) -> np.ndarray:
    """
    Draw a plate box with text on the image.
    
    Args:
        img: Input image (BGR).
        plate_text: Plate text.
        bbox: Plate bounding box coordinates (x1, y1, x2, y2).
    
    Returns:
        np.ndarray: Image with plate box and text.
    """
    x1, y1, x2, y2 = map(int, bbox)
    plate_w = x2 - x1
    plate_h = int(plate_w * 0.25)

    # Skip drawing if plate is too small
    if plate_w < 60 or plate_h < 20:
        return img

    px1, py1 = x1, max(0, y1 - plate_h - 10)
    px2, py2 = x1 + plate_w, y1 - 10

    # Convert to PIL for drawing text
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    draw = ImageDraw.Draw(pil_img)

    # Draw plate box
    draw.rectangle([px1, py1, px2, py2], fill="white", outline="blue", width=3)

    # Format text
    plate_text = format_plate_text(plate_text)

    # Set font size
    font_size = max(12, plate_h - 10)
    font = ImageFont.truetype(FONT_PATH, font_size)

    # Adjust font size to fit the box
    while True:
        tw, th = draw.textbbox((0, 0), plate_text, font=font)[2:]
        if tw <= (plate_w - 8) and th <= (plate_h - 5):
            break
        font_size -= 1
        if font_size <= 12:
            break
        font = ImageFont.truetype(FONT_PATH, font_size)

    # Center text in the box
    text_x = px1 + (plate_w - tw) // 2
    text_y = py1 + (plate_h - th) // 2
    draw.text((text_x, text_y), plate_text, font=font, fill="black")

    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

def add_zoom_preview(img: np.ndarray, crop: np.ndarray, plate_text: str, bbox: tuple) -> np.ndarray:
    """
    Add a zoomed-in preview of the plate above the plate box.
    
    Args:
        img: Main image (BGR).
        crop: Cropped plate image.
        plate_text: Plate text.
        bbox: Plate bounding box coordinates (x1, y1, x2, y2).
    
    Returns:
        np.ndarray: Image with zoomed plate preview.
    """
    x1, y1, x2, y2 = map(int, bbox)
    zoom_w, zoom_h = 250, 80
    crop_resized = cv2.resize(crop, (zoom_w, zoom_h))

    # Convert to PIL for text rendering
    img_rgb = cv2.cvtColor(crop_resized, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    draw = ImageDraw.Draw(pil_img)

    # Set font
    font = ImageFont.truetype(FONT_PATH, 32)
    plate_text = format_plate_text(plate_text)

    tw, th = draw.textbbox((0, 0), plate_text, font=font)[2:]
    text_x = (zoom_w - tw) // 2
    text_y = zoom_h - th - 5

    # Draw white background behind text
    draw.rectangle([text_x-4, text_y-4, text_x+tw+4, text_y+th+4], fill="white")
    draw.text((text_x, text_y), plate_text, font=font, fill="black")

    crop_annotated = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    # Position zoom preview above the plate
    cx = (x1 + x2) // 2
    cy = max(0, y1 - zoom_h - 20)
    left = max(0, cx - zoom_w // 2)
    right = min(img.shape[1], left + zoom_w)

    # Paste zoom preview onto the image
    img[cy:cy+zoom_h, left:right] = crop_annotated[:, :right-left]

    # Draw connecting arrow
    cv2.line(img, (cx, cy+zoom_h), ((x1+x2)//2, y1), (255, 0, 0), 2)

    return img

def process_image(img_path: str, plate_model, char_model, classes: list, save_path: str = "out.jpg") -> None:
    """
    Process an image to detect and display plates.
    
    Args:
        img_path: Path to the input image.
        plate_model: YOLO model for plate detection.
        char_model: YOLO model for character detection.
        classes: List of allowed characters.
        save_path: Path to save the output image.
    """
    img = cv2.imread(img_path)
    if img is None:
        print(f"Error: Could not read image: {img_path}")
        return

    results_plate = plate_model(img)

    for r in results_plate:
        for box in r.boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
            crop = img[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            results_char = char_model(crop)[0]
            chars = [(cbox.xyxy[0].cpu().numpy().astype(int)[0], 
                     classes[int(cbox.cls.cpu().numpy())]) 
                     for cbox in results_char.boxes]
            chars_sorted = sorted(chars, key=lambda x: x[0])
            plate_text_raw = "".join(c[1] for c in chars_sorted)

            if validate_plate(plate_text_raw, classes):
                print(f"Valid plate: {plate_text_raw}")
                img = draw_plate_box(img, plate_text_raw, (x1, y1, x2, y2))
                if (x2 - x1) < 100:
                    img = add_zoom_preview(img, crop, plate_text_raw, (x1, y1, x2, y2))
            else:
                print(f"Invalid plate: {plate_text_raw}")

    cv2.imwrite(save_path, img)
    print(f"Saved: {save_path}")

def process_video(video_path: str, output_path: str, plate_model, char_model, classes: list, 
                 process_interval: int = 10) -> None:
    """
    Process a video to detect and display plates.
    
    Args:
        video_path: Path to the input video.
        output_path: Path to save the output video.
        plate_model: YOLO model for plate detection.
        char_model: YOLO model for character detection.
        classes: List of allowed characters.
        process_interval: Frame interval for processing.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not read video: {video_path}")
        return

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))

    frame_count = 0
    last_plate_results = []
    last_processed_frame = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count % process_interval == 0:
            last_plate_results = []
            results_plate = plate_model(frame)

            for r in results_plate:
                for box in r.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    crop = frame[y1:y2, x1:x2]
                    if crop.size == 0:
                        continue

                    results_char = char_model(crop)[0]
                    chars = [(cbox.xyxy[0].cpu().numpy().astype(int)[0], 
                             classes[int(cbox.cls.cpu().numpy())]) 
                             for cbox in results_char.boxes]
                    chars_sorted = sorted(chars, key=lambda x: x[0])
                    plate_text_raw = "".join(c[1] for c in chars_sorted)

                    if validate_plate(plate_text_raw, classes):
                        last_plate_results.append((plate_text_raw, (x1, y1, x2, y2)))
                        print(f"Valid plate: {plate_text_raw}")
                    else:
                        print(f"Invalid plate: {plate_text_raw}")

            if last_plate_results:
                frame_copy = frame.copy()
                for plate_text, (x1, y1, x2, y2) in last_plate_results:
                    frame_copy = draw_plate_box(frame_copy, plate_text, (x1, y1, x2, y2))
                    if (x2 - x1) < 100:
                        frame_copy = add_zoom_preview(frame_copy, frame[y1:y2, x1:x2], 
                                                    plate_text, (x1, y1, x2, y2))
                last_processed_frame = frame_copy
            else:
                last_processed_frame = frame.copy()

        out.write(last_processed_frame if last_processed_frame is not None else frame)
        
        frame_count += 1
        if frame_count % 50 == 0:
            print(f"Processed {frame_count} frames...")

    cap.release()
    out.release()
    print(f"Output saved: {output_path}")

if __name__ == "__main__":
    # Select model files at startup (saved paths are remembered in model_config.json).
    plate_model_path, char_model_path = choose_model_files()
    print(f"Plate model: {plate_model_path}")
    print(f"OCR model: {char_model_path}")
    plate_model = YOLO(plate_model_path)
    char_model = YOLO(char_model_path)
    classes = load_classes(CLASSES_PATH)

    # Process images
    images = [
        'sample/images/day_08686.jpg',
        'sample/images/day_03309.jpg',
        'sample/images/day_03466.jpg',
        'sample/images/day_03464.jpg',
        'sample/images/day_03462.jpg',
        'sample/images/day_03427.jpg',
        'sample/images/day_03424.jpg',
        'sample/images/day_03359.jpg',
        'sample/images/day_04943.jpg',
        'sample/images/day_07839.jpg',
        'sample/images/night (4020).jpg'
    ]
    for i, image in enumerate(images, 1):
        process_image(image, plate_model, char_model, classes, save_path=f"results/images/{i}.jpg")

    # Process video
    
    # process_video('sample/videos/1.mp4', 'results/videos/output.mp4', plate_model, char_model, classes, process_interval=20)