import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
import math
import time
import os
from datetime import datetime

class UIButton:
    def __init__(self, x, y, w, h, text, action_id, bg_color=(40, 40, 40), text_color=(255, 255, 255)):
        self.rect = (x, y, w, h)
        self.text = text
        self.action_id = action_id
        self.bg_color = bg_color
        self.text_color = text_color
        
    def draw(self, frame, is_hovered=False, is_active=False):
        x, y, w, h = self.rect
        color = (100, 100, 100) if is_hovered else self.bg_color
        if is_active:
            color = (0, 200, 0) # Highlight active tools
            
        cv2.rectangle(frame, (x, y), (x+w, y+h), color, cv2.FILLED)
        cv2.rectangle(frame, (x, y), (x+w, y+h), (200, 200, 200), 2)
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_size = cv2.getTextSize(self.text, font, 0.6, 2)[0]
        text_x = x + (w - text_size[0]) // 2
        text_y = y + (h + text_size[1]) // 2
        cv2.putText(frame, self.text, (text_x, text_y), font, 0.6, self.text_color, 2)

    def is_clicked(self, px, py):
        x, y, w, h = self.rect
        return x <= px <= x+w and y <= py <= y+h

class VirtualDrawingBoard:
    def __init__(self, camera_index=0):
        # 1. Initialize Camera
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        # 2. MediaPipe Tasks API Setup
        base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=2,
            min_hand_detection_confidence=0.7,
            min_hand_presence_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        
        # 3. Canvas & Undo/Redo State
        self.canvas = np.zeros((720, 1280, 3), dtype=np.uint8)
        self.history = [self.canvas.copy()] # Stack for undo
        
        # 4. Drawing State
        self.colors = {
            "Red": (0, 0, 255), "Green": (0, 255, 0), "Blue": (255, 0, 0),
            "Yellow": (0, 255, 255), "White": (255, 255, 255), "Eraser": (0, 0, 0)
        }
        self.current_color = self.colors["Green"]
        self.current_tool = "Freehand" # Freehand, Neon, Line, Rect, Circle, AutoShape
        self.brush_size = 8
        self.is_drawing = False
        self.prev_x, self.prev_y = 0, 0
        
        # 5. Smart Shape Tracking
        self.shape_start_pt = None
        self.current_path = []
        
        # 6. UI Setup
        self.buttons = []
        self._setup_ui()
        
        self.cooldown_time = 0
        
    def _setup_ui(self):
        # Colors
        bx = 20
        for name, color in self.colors.items():
            bg = color if name != "Eraser" else (50, 50, 50)
            txt_col = (0, 0, 0) if name in ["White", "Yellow", "Green"] else (255, 255, 255)
            self.buttons.append(UIButton(bx, 10, 80, 40, name, f"color_{name}", bg, txt_col))
            bx += 90
            
        # Tools
        bx += 20
        for tool in ["Freehand", "Neon", "AutoShape"]:
            self.buttons.append(UIButton(bx, 10, 110, 40, tool, f"tool_{tool}"))
            bx += 120
            
        # Actions
        bx = 1280 - 280
        self.buttons.append(UIButton(bx, 10, 80, 40, "Undo", "action_undo", (100, 50, 50)))
        self.buttons.append(UIButton(bx+90, 10, 80, 40, "Clear", "action_clear", (50, 50, 150)))
        self.buttons.append(UIButton(bx+180, 10, 80, 40, "Save", "action_save", (50, 150, 50)))

    def save_state(self):
        if len(self.history) > 20:
            self.history.pop(0)
        self.history.append(self.canvas.copy())

    def undo(self):
        if len(self.history) > 1:
            self.history.pop()
            self.canvas = self.history[-1].copy()

    def draw_landmarks_custom(self, frame, landmarks, w, h):
        CONNECTIONS = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (17, 18), (18, 19), (19, 20),
            (0, 17)
        ]
        for pt in landmarks:
            cx, cy = int(pt.x * w), int(pt.y * h)
            cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)
        for c in CONNECTIONS:
            p1, p2 = landmarks[c[0]], landmarks[c[1]]
            x1, y1 = int(p1.x * w), int(p1.y * h)
            x2, y2 = int(p2.x * w), int(p2.y * h)
            cv2.line(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    def draw_neon_line(self, img, pt1, pt2, color, thickness):
        # Glow effect
        cv2.line(img, pt1, pt2, (int(color[0]*0.4), int(color[1]*0.4), int(color[2]*0.4)), thickness * 3)
        cv2.line(img, pt1, pt2, color, thickness)
        cv2.line(img, pt1, pt2, (255, 255, 255), max(1, thickness // 3))

    def process_autoshape(self):
        if len(self.current_path) < 5:
            return
            
        pts = np.array(self.current_path)
        x, y, w, h = cv2.boundingRect(pts)
        start_pt = self.current_path[0]
        end_pt = self.current_path[-1]
        
        dist = math.hypot(end_pt[0] - start_pt[0], end_pt[1] - start_pt[1])
        
        color = self.current_color if self.current_color != (0,0,0) else (255,255,255)
        
        if dist > max(w, h) * 0.5:
            # It's an open line
            cv2.line(self.canvas, start_pt, end_pt, color, self.brush_size)
        else:
            # Closed shape - Rectangle or Circle
            # Calculate aspect ratio of bounding box
            aspect_ratio = float(w) / h if h > 0 else 1.0
            if 0.75 <= aspect_ratio <= 1.3:
                # Circle
                center = (x + w//2, y + h//2)
                radius = max(w, h) // 2
                cv2.circle(self.canvas, center, radius, color, self.brush_size)
            else:
                # Rectangle
                cv2.rectangle(self.canvas, (x, y), (x+w, y+h), color, self.brush_size)

    def run(self):
        print("Starting Advanced Virtual Drawing Board Pro...")
        while self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                break
                
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            
            # Ensure canvas size matches
            if self.canvas.shape != frame.shape:
                self.canvas = np.zeros((h, w, 3), dtype=np.uint8)
                self.history = [self.canvas.copy()]

            # MediaPipe processing
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            detection_result = self.detector.detect(mp_image)

            # Draw UI
            hover_action = None
            
            if detection_result.hand_landmarks:
                for idx, landmarks in enumerate(detection_result.hand_landmarks):
                    self.draw_landmarks_custom(frame, landmarks, w, h)
                    
                    # Get index and thumb tips
                    index_tip = landmarks[8]
                    thumb_tip = landmarks[4]
                    ix, iy = int(index_tip.x * w), int(index_tip.y * h)
                    tx, ty = int(thumb_tip.x * w), int(thumb_tip.y * h)
                    
                    # Hover cursor (Laser Pointer)
                    cv2.circle(frame, (ix, iy), 8, (0, 200, 255), -1)
                    cv2.circle(frame, (ix, iy), 12, (255, 255, 255), 2)
                    
                    dist_pinch = math.hypot(ix - tx, iy - ty)
                    is_pinching = dist_pinch < 40
                    
                    # Check UI interactions
                    if iy < 70:
                        for btn in self.buttons:
                            if btn.is_clicked(ix, iy):
                                btn.draw(frame, is_hovered=True)
                                if is_pinching and time.time() - self.cooldown_time > 0.5:
                                    hover_action = btn.action_id
                                    self.cooldown_time = time.time()
                                    # Visual click feedback
                                    cv2.circle(frame, (ix, iy), 20, (0, 255, 0), -1)
                    else:
                        # Drawing logic
                        if is_pinching:
                            if not self.is_drawing:
                                self.is_drawing = True
                                self.prev_x, self.prev_y = ix, iy
                                self.shape_start_pt = (ix, iy)
                                self.current_path = [(ix, iy)]
                            else:
                                if self.current_tool == "Freehand":
                                    cv2.line(self.canvas, (self.prev_x, self.prev_y), (ix, iy), self.current_color, self.brush_size)
                                elif self.current_tool == "Neon":
                                    self.draw_neon_line(self.canvas, (self.prev_x, self.prev_y), (ix, iy), self.current_color, self.brush_size)
                                elif self.current_tool == "AutoShape":
                                    self.current_path.append((ix, iy))
                                    # Draw temporary path on frame
                                    for i in range(1, len(self.current_path)):
                                        cv2.line(frame, self.current_path[i-1], self.current_path[i], (150, 150, 150), 2)
                                
                                self.prev_x, self.prev_y = ix, iy
                        else:
                            if self.is_drawing:
                                self.is_drawing = False
                                if self.current_tool == "AutoShape":
                                    self.process_autoshape()
                                self.save_state()

            # Process UI Clicks
            if hover_action:
                if hover_action.startswith("color_"):
                    c_name = hover_action.split("_")[1]
                    self.current_color = self.colors[c_name]
                    if self.current_tool == "Eraser" and c_name != "Eraser":
                        self.current_tool = "Freehand" # Auto switch out of eraser
                elif hover_action.startswith("tool_"):
                    self.current_tool = hover_action.split("_")[1]
                elif hover_action == "action_undo":
                    self.undo()
                elif hover_action == "action_clear":
                    self.canvas[:] = 0
                    self.save_state()
                elif hover_action == "action_save":
                    if not os.path.exists("exports"):
                        os.makedirs("exports")
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    cv2.imwrite(f"exports/drawing_{ts}.png", self.canvas)
                    cv2.putText(frame, "SAVED!", (500, 300), cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 255, 0), 5)

            # Draw UI
            cv2.rectangle(frame, (0, 0), (1280, 60), (30, 30, 30), cv2.FILLED)
            for btn in self.buttons:
                is_active = False
                if btn.action_id == f"color_{[k for k,v in self.colors.items() if v == self.current_color][0]}":
                    is_active = True
                if btn.action_id == f"tool_{self.current_tool}":
                    is_active = True
                btn.draw(frame, is_active=is_active)

            # Merge Canvas and Frame
            gray = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
            mask_inv = cv2.bitwise_not(mask)
            
            frame_bg = cv2.bitwise_and(frame, frame, mask=mask_inv)
            frame_fg = cv2.bitwise_and(self.canvas, self.canvas, mask=mask)
            combined = cv2.add(frame_bg, frame_fg)

            cv2.imshow("Advanced Virtual Drawing Board Pro", combined)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        self.cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    app = VirtualDrawingBoard()
    app.run()
