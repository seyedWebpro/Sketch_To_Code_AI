import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

OUTPUT_DIR = Path("static/samples")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def create_paper_background(width=800, height=600):
    """Creates a slightly warm, textured paper background with light grid/lines."""
    # Base paper color (cream white)
    img = Image.new("RGB", (width, height), color=(250, 249, 246))
    draw = ImageDraw.Draw(img)
    
    # Draw faint grid dots or lines representing notebook / sketchpad
    grid_spacing = 30
    for x in range(0, width, grid_spacing):
        draw.line([(x, 0), (x, height)], fill=(238, 236, 230), width=1)
    for y in range(0, height, grid_spacing):
        draw.line([(0, y), (width, y)], fill=(238, 236, 230), width=1)
        
    return img, draw

def add_sketchy_rect(draw, xy, fill=None, outline=(40, 40, 45), width=2):
    """Draws a slightly organic, hand-drawn looking rectangle."""
    x0, y0, x1, y1 = xy
    # Add slight jitter to endpoints
    draw.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=width)

def add_image_box(draw, xy):
    """Draws the classic wireframe image placeholder: box with an X inside."""
    x0, y0, x1, y1 = xy
    add_sketchy_rect(draw, [x0, y0, x1, y1], fill=(245, 245, 240), outline=(50, 50, 55), width=2)
    draw.line([(x0, y0), (x1, y1)], fill=(70, 70, 75), width=2)
    draw.line([(x0, y1), (x1, y0)], fill=(70, 70, 75), width=2)

def generate_landing_sketch():
    img, draw = create_paper_background(800, 600)
    
    # 1. Navbar
    add_sketchy_rect(draw, [30, 25, 770, 75], fill=(255, 255, 255), outline=(30, 30, 35), width=2)
    # Logo text / box
    add_sketchy_rect(draw, [660, 35, 750, 65], fill=(79, 70, 229), outline=(40, 40, 40), width=2)
    draw.text((680, 42), "LOGO", fill=(255, 255, 255))
    # Nav links
    for i, offset in enumerate([540, 440, 340]):
        draw.line([(offset, 50), (offset + 60, 50)], fill=(80, 80, 85), width=4)
    # Sign up button
    add_sketchy_rect(draw, [50, 35, 140, 65], fill=(30, 30, 35), outline=(20, 20, 20), width=2)
    draw.text((68, 43), "SIGN UP", fill=(255, 255, 255))
    
    # 2. Hero Section
    # Headline (thick bars)
    draw.line([(420, 140), (760, 140)], fill=(20, 20, 25), width=8)
    draw.line([(480, 165), (760, 165)], fill=(20, 20, 25), width=8)
    # Paragraph lines
    draw.line([(400, 200), (760, 200)], fill=(120, 120, 125), width=3)
    draw.line([(440, 220), (760, 220)], fill=(120, 120, 125), width=3)
    draw.line([(520, 240), (760, 240)], fill=(120, 120, 125), width=3)
    # Hero CTA Button
    add_sketchy_rect(draw, [580, 275, 760, 320], fill=(79, 70, 229), outline=(40, 40, 40), width=2)
    draw.text((620, 290), "GET STARTED", fill=(255, 255, 255))
    
    # Hero Image Box with X
    add_image_box(draw, [40, 125, 360, 335])
    
    # 3. Features Section (3 Cards)
    card_w = 225
    for i in range(3):
        cx0 = 40 + i * (card_w + 25)
        cx1 = cx0 + card_w
        add_sketchy_rect(draw, [cx0, 380, cx1, 560], fill=(255, 255, 255), outline=(50, 50, 55), width=2)
        # Card image
        add_image_box(draw, [cx0 + 20, 400, cx1 - 20, 470])
        # Card title & lines
        draw.line([(cx0 + 30, 495), (cx1 - 30, 495)], fill=(40, 40, 45), width=4)
        draw.line([(cx0 + 40, 515), (cx1 - 40, 515)], fill=(130, 130, 135), width=2)
        draw.line([(cx0 + 50, 530), (cx1 - 50, 530)], fill=(130, 130, 135), width=2)
        
    img.save(OUTPUT_DIR / "sample_landing.png")
    print("Saved sample_landing.png")

def generate_dashboard_sketch():
    img, draw = create_paper_background(800, 600)
    
    # Sidebar
    add_sketchy_rect(draw, [25, 25, 200, 575], fill=(255, 255, 255), outline=(40, 40, 45), width=2)
    # Logo
    add_sketchy_rect(draw, [45, 45, 180, 80], fill=(30, 30, 35), outline=(20, 20, 20), width=2)
    draw.text((75, 55), "DASHBOARD", fill=(255, 255, 255))
    # Menu Items
    for y in [120, 170, 220, 270, 320]:
        draw.ellipse([45, y, 65, y + 20], fill=(79, 70, 229))
        draw.line([(80, y + 10), (175, y + 10)], fill=(80, 80, 85), width=4)
        
    # Top Metrics (3 KPI boxes)
    metric_w = 165
    for i in range(3):
        mx0 = 230 + i * (metric_w + 25)
        mx1 = mx0 + metric_w
        add_sketchy_rect(draw, [mx0, 25, mx1, 135], fill=(255, 255, 255), outline=(50, 50, 55), width=2)
        draw.line([(mx0 + 20, 50), (mx1 - 40, 50)], fill=(130, 130, 135), width=3)
        draw.line([(mx0 + 20, 90), (mx1 - 20, 90)], fill=(20, 20, 25), width=6)
        
    # Main Chart Box
    add_sketchy_rect(draw, [230, 160, 775, 340], fill=(255, 255, 255), outline=(50, 50, 55), width=2)
    draw.text((250, 180), "ANALYTICS CHART", fill=(60, 60, 65))
    # Chart zigzag line
    points = [(260, 290), (330, 250), (410, 270), (490, 220), (570, 240), (660, 190), (740, 210)]
    for i in range(len(points) - 1):
        draw.line([points[i], points[i+1]], fill=(79, 70, 229), width=3)
        draw.ellipse([points[i][0] - 4, points[i][1] - 4, points[i][0] + 4, points[i][1] + 4], fill=(79, 70, 229))
        
    # Bottom Table Box
    add_sketchy_rect(draw, [230, 360, 775, 575], fill=(255, 255, 255), outline=(50, 50, 55), width=2)
    draw.text((250, 375), "RECENT TRANSACTIONS", fill=(60, 60, 65))
    # Table header line
    draw.line([(245, 410), (760, 410)], fill=(40, 40, 45), width=2)
    # Table row lines
    for ty in [450, 490, 530]:
        draw.line([(245, ty), (760, ty)], fill=(210, 210, 215), width=1)
        draw.line([(260, ty - 15), (360, ty - 15)], fill=(80, 80, 85), width=3)
        draw.line([(440, ty - 15), (540, ty - 15)], fill=(120, 120, 125), width=3)
        draw.line([(660, ty - 15), (740, ty - 15)], fill=(16, 185, 129), width=4)
        
    img.save(OUTPUT_DIR / "sample_dashboard.png")
    print("Saved sample_dashboard.png")

def generate_form_sketch():
    img, draw = create_paper_background(800, 600)
    
    # Form Card Center
    fx0, fy0, fx1, fy1 = 180, 50, 620, 550
    add_sketchy_rect(draw, [fx0, fy0, fx1, fy1], fill=(255, 255, 255), outline=(35, 35, 40), width=2)
    
    # Form Title
    draw.line([(250, 95), (550, 95)], fill=(20, 20, 25), width=6)
    draw.line([(280, 120), (520, 120)], fill=(130, 130, 135), width=3)
    
    # Input 1: Name
    draw.line([(220, 170), (320, 170)], fill=(60, 60, 65), width=3)
    add_sketchy_rect(draw, [220, 185, 580, 225], fill=(250, 250, 250), outline=(100, 100, 105), width=2)
    draw.text((235, 195), "Full Name...", fill=(180, 180, 185))
    
    # Input 2: Mobile / Email
    draw.line([(220, 255), (340, 255)], fill=(60, 60, 65), width=3)
    add_sketchy_rect(draw, [220, 270, 580, 310], fill=(250, 250, 250), outline=(100, 100, 105), width=2)
    draw.text((235, 280), "user@example.com / 0912...", fill=(180, 180, 185))
    
    # Input 3: Amount or Promo
    draw.line([(220, 340), (300, 340)], fill=(60, 60, 65), width=3)
    add_sketchy_rect(draw, [220, 355, 580, 395], fill=(250, 250, 250), outline=(100, 100, 105), width=2)
    draw.text((235, 365), "Discount Code...", fill=(180, 180, 185))
    
    # Checkbox
    add_sketchy_rect(draw, [220, 425, 240, 445], outline=(50, 50, 55), width=2)
    draw.line([(222, 435), (228, 442)], fill=(16, 185, 129), width=2)
    draw.line([(228, 442), (238, 428)], fill=(16, 185, 129), width=2)
    draw.line([(255, 435), (450, 435)], fill=(100, 100, 105), width=2)
    
    # Submit Button
    add_sketchy_rect(draw, [220, 475, 580, 520], fill=(79, 70, 229), outline=(40, 40, 40), width=2)
    draw.text((360, 490), "SUBMIT & PAY", fill=(255, 255, 255))
    
    img.save(OUTPUT_DIR / "sample_form.png")
    print("Saved sample_form.png")

if __name__ == "__main__":
    generate_landing_sketch()
    generate_dashboard_sketch()
    generate_form_sketch()
    print("All sample sketches successfully generated.")
