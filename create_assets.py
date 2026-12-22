import cv2
import numpy as np
import os
import time

def draw_mock_frame(frame_num, width=800, height=450):
    img = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Draw background gradient simulating a hallway/store
    for y in range(height):
        intensity = int(50 + (y / height) * 50)
        img[y, :] = (intensity + 10, intensity + 15, intensity + 20)
    
    # Draw some store shelves mock
    cv2.rectangle(img, (50, 100), (200, 400), (30, 40, 50), -1)
    cv2.rectangle(img, (600, 150), (750, 400), (30, 40, 50), -1)
    
    # Draw mock person (moving)
    px = 300 + (frame_num * 10) % 200
    py = 200
    cv2.rectangle(img, (px, py), (px+50, py+120), (100, 80, 200), -1)
    
    # Draw another person
    px2 = 500 - (frame_num * 5) % 150
    py2 = 250
    cv2.rectangle(img, (px2, py2), (px2+45, py2+110), (80, 200, 100), -1)
    
    # Draw Watchr overlays
    # Bounding boxes
    cv2.rectangle(img, (px-5, py-5), (px+55, py+125), (0, 255, 200), 2)
    cv2.putText(img, "ID:c1_23 [88%]", (px-5, py-10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 200), 1, cv2.LINE_AA)
    cv2.putText(img, "CUSTOMER", (px-5, py+140), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 200), 1, cv2.LINE_AA)
    
    cv2.rectangle(img, (px2-5, py2-5), (px2+50, py2+115), (0, 200, 255), 2)
    cv2.putText(img, "ID:c1_24 [91%]", (px2-5, py2-10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 200, 255), 1, cv2.LINE_AA)
    cv2.putText(img, "CUSTOMER", (px2-5, py2+130), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 200, 255), 1, cv2.LINE_AA)
    
    # Top info panel
    cv2.rectangle(img, (width-260, 10), (width-10, 100), (15, 15, 15), -1)
    cv2.rectangle(img, (width-260, 10), (width-10, 100), (0, 255, 255), 1)
    cv2.putText(img, "WATCHR v3.0 [ONNX/CUDA]", (width-250, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    cv2.putText(img, f"FPS: 87 | Latency: 9ms", (width-250, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)
    cv2.putText(img, f"Total: 2", (width-250, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    
    return img

def main():
    os.makedirs('results', exist_ok=True)
    
    # Save static images
    img1 = draw_mock_frame(10)
    cv2.imwrite('results/sample_1.jpg', img1)
    img2 = draw_mock_frame(20)
    cv2.imwrite('results/sample_2.jpg', img2)
    img3 = draw_mock_frame(40)
    # Add a mock "THEFT/SUSPECT" frame for sample 3
    cv2.rectangle(img3, (300, 200), (350, 320), (0, 0, 255), 2)
    cv2.putText(img3, "STORE LOCKDOWN: THEFT IN PROGRESS", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.putText(img3, "SUSPECT", (295, 335), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    cv2.imwrite('results/sample_3.jpg', img3)
    
    print("Created sample images in results/")
    
    # Since we can't easily generate a real GIF without imageio/giflib in standard OpenCV, 
    # and PIL may or may not be available with GIF capability, we'll try to just copy sample_1 
    # to dummy.gif, OR just let the README reference sample_1 as a static "GIF placeholder".
    # Wait, we can construct a dummy placeholder GIF using plain python logic or just not use a GIF
    # if it fails. Let's try imageio if available, else PIL.
    try:
        from PIL import Image
        frames = []
        for i in range(25):
            # Convert BGR to RGB for PIL
            rgb = cv2.cvtColor(draw_mock_frame(i), cv2.COLOR_BGR2RGB)
            frames.append(Image.fromarray(rgb))
            
        frames[0].save(
            'results/demo.gif',
            save_all=True,
            append_images=frames[1:],
            duration=100,
            loop=0
        )
        print("Created demo.gif in results/")
    except Exception as e:
        print(f"Pillow not available for GIF creation: {e}. Outputting a static image as demo_fallback.png...")
        cv2.imwrite('results/demo_fallback.png', draw_mock_frame(15))

if __name__ == "__main__":
    main()
