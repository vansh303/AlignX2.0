import cv2
import mediapipe as mp
import asyncio
import numpy as np
import time
import math
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Any

# --- APP SETUP ---
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- EXERCISE DATABASE ---
EXERCISES_DB = [
    # KIDS
    {"id": "kids-neck-1", "custom_id": "kids-neck", "name": "Giraffe Stretch", "age": "Kids", "part": "Neck", "difficulty": "Easy", "instructions": ["Stand tall", "Look up", "Look down"], "video": ""},
    {"id": "kids-shoulder-1", "custom_id": "kids-shoulder", "name": "Airplane Spins", "age": "Kids", "part": "Shoulder", "difficulty": "Fun", "instructions": ["Arms out", "Spin circles"], "video": ""},
    {"id": "kids-legs-1", "custom_id": "kids-legs", "name": "Frog Jumps", "age": "Kids", "part": "Legs", "difficulty": "Medium", "instructions": ["Squat down", "Jump up!"], "video": ""},
    # TEENS
    {"id": "teen-neck-1", "custom_id": "teen-neck", "name": "Gamer Neck Reset", "age": "Teens", "part": "Neck", "difficulty": "Easy", "instructions": ["Chin tuck", "Hold 5s"], "video": ""},
    {"id": "teen-back-1", "custom_id": "teen-back", "name": "Wall Angels", "age": "Teens", "part": "Back", "difficulty": "Hard", "instructions": ["Back to wall", "Arms up/down"], "video": ""},
    # ADULTS
    {"id": "adult-neck-1", "custom_id": "adult-neck", "name": "Cervical Retraction", "age": "Adults", "part": "Neck", "difficulty": "Easy", "instructions": ["Tuck chin back", "Hold 3s"], "video": "https://youtube.com/shorts/yDZJ4ac6SxU?si=7T5rkw3mEZ6I98ST"},
    {"id": "adult-shoulder-1", "custom_id": "adult-shoulder", "name": "Side Arm Raises", "age": "Adults", "part": "Shoulder", "difficulty": "Medium", "instructions": ["Raise arms", "Lower slowly"], "video": ""},
    {"id": "adult-legs-1", "custom_id": "adult-legs", "name": "Air Squats", "age": "Adults", "part": "Legs", "difficulty": "Medium", "instructions": ["Squat down", "Stand up"], "video": ""},
    # SENIORS
    {"id": "senior-neck-1", "custom_id": "senior-neck", "name": "Gentle Rotation", "age": "Seniors", "part": "Neck", "difficulty": "Easy", "instructions": ["Look left", "Look right"], "video": ""},
    {"id": "senior-legs-1", "custom_id": "senior-legs", "name": "Seated March", "age": "Seniors", "part": "Legs", "difficulty": "Easy", "instructions": ["Lift knee", "Lower"], "video": ""}
]

# --- VOICE COMMANDS DICTIONARY ---
VOICE_PROMPTS = {
    "shoulder": {
        "lift": "Engage shoulders, raise arms",
        "higher": "Lift elbows to shoulder height",
        "lower": "Arms too high, lower slightly",
        "extend": "Straighten your elbows fully",
        "perfect": "Perfect T-Pose, hold steadily"
    },
    "squat": {
        "start": "Stand with feet shoulder-width apart",
        "lower": "Push hips back, lower down",
        "depth": "Go deeper, aim for parallel",
        "posture": "Keep your chest lifted up",
        "perfect": "Excellent squat form, drive up"
    },
    "neck": {
        "tuck": "Gently tuck chin back",
        "hold": "Hold the retraction",
        "neutral": "Relax neck to center",
        "perfect": "Good cervical alignment"
    }
}

# --- ADVANCED AI ENGINE ---
class PoseAnalyzer:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5, model_complexity=1)
        self.drawing = mp.solutions.drawing_utils
        
        # State Variables
        self.feedback = "Waiting for subject..."
        self.efi_score = 0.0
        self.intensity_class = "Low"
        self.reps_recommendation = "10 reps"
        
        # Velocity Calculation State
        self.prev_landmarks = None
        self.prev_time = time.time()
        
        # User defaults
        self.user_weight_kg = 70.0
        self.user_age_group = "Adults" 

    def calculate_angle(self, a, b, c):
        """ Calculates angle between three points (a-b-c) """
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        
        radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
        angle = np.abs(radians*180.0/np.pi)
        
        if angle > 180.0:
            angle = 360-angle
        return angle

    def calculate_velocity(self, current_landmarks):
        """ Calculates aggregate movement speed of key joints """
        if self.prev_landmarks is None:
            self.prev_landmarks = current_landmarks
            self.prev_time = time.time()
            return 0.0

        current_time = time.time()
        dt = current_time - self.prev_time
        if dt == 0: return 0.0

        # Key joints for movement tracking (Wrists, Ankles, Shoulders)
        indices = [11, 12, 15, 16, 23, 24, 27, 28] 
        total_displacement = 0.0

        for idx in indices:
            curr = current_landmarks[idx]
            prev = self.prev_landmarks[idx]
            # Euclidean distance
            dist = math.sqrt((curr.x - prev.x)**2 + (curr.y - prev.y)**2)
            total_displacement += dist

        velocity = total_displacement / dt
        
        # Update state
        self.prev_landmarks = current_landmarks
        self.prev_time = current_time
        
        return velocity

    def calculate_efi(self, velocity, joint_deviation):
        """
        Estimated Force Index (EFI) Formula:
        EFI = (Movement Speed * 50) + (Angle Deviation * 0.5) + (Weight Factor * 0.2)
        """
        weight_factor = self.user_weight_kg / 70.0 # Normalized against 70kg standard
        
        efi = (velocity * 50) + (joint_deviation * 0.5) + (weight_factor * 20)
        return min(100.0, max(0.0, efi)) # Clamp 0-100

    def classify_intensity(self, efi):
        if efi < 30:
            return "Low Intensity", (0, 255, 0) # Green
        elif efi < 70:
            return "Medium Intensity", (0, 255, 255) # Yellow
        else:
            return "High Intensity", (0, 0, 255) # Red

    def get_recommendations(self, intensity, age_group):
        """ Dynamic Recommendation Engine based on Intensity & Age """
        
        # SENIOR SAFETY OVERRIDE
        if age_group == "Seniors":
            if intensity == "High Intensity":
                return {
                    "reps": "STOP / SLOW DOWN",
                    "sets": "0",
                    "tempo": "Dangerous Pace",
                    "rest": "Immediate",
                    "warning": "Movement too fast for safety."
                }
            elif intensity == "Medium Intensity":
                return {"reps": "8-10 reps", "sets": "2 sets", "tempo": "Slow & Controlled", "rest": "60s"}
            else:
                return {"reps": "12-15 reps", "sets": "3 sets", "tempo": "Normal", "rest": "45s"}
        
        # STANDARD LOGIC
        if intensity == "High Intensity":
            return {"reps": "6-8 (Power)", "sets": "4 sets", "tempo": "Explosive", "rest": "90s"}
        elif intensity == "Medium Intensity":
            return {"reps": "10-12 (Hypertrophy)", "sets": "3 sets", "tempo": "Controlled", "rest": "60s"}
        else:
            return {"reps": "15+ (Endurance)", "sets": "2 sets", "tempo": "Continuous", "rest": "30s"}

    def draw_text_overlay(self, image, text_lines, color=(255, 255, 255), start_y=30):
        """ Helper for clean, context-aware text rendering """
        for i, line in enumerate(text_lines):
            y_pos = start_y + (i * 30)
            # Draw shadow
            cv2.putText(image, line, (22, y_pos + 2), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
            # Draw text
            cv2.putText(image, line, (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)

    def process(self, frame):
        if frame is None: return None
        
        # Flip frame for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Image Prep
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = self.pose.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        h, w, _ = image.shape

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            
            # --- EXTRACT KEYPOINTS ---
            nose = [landmarks[0].x, landmarks[0].y]
            left_shoulder = [landmarks[11].x, landmarks[11].y]
            right_shoulder = [landmarks[12].x, landmarks[12].y]
            left_elbow = [landmarks[13].x, landmarks[13].y]
            left_wrist = [landmarks[15].x, landmarks[15].y]
            left_hip = [landmarks[23].x, landmarks[23].y]
            left_knee = [landmarks[25].x, landmarks[25].y]
            left_ankle = [landmarks[27].x, landmarks[27].y]

            # --- CALCULATE ANGLES ---
            arm_angle = self.calculate_angle(left_shoulder, left_elbow, left_wrist)
            lift_angle = self.calculate_angle(left_hip, left_shoulder, left_elbow)
            knee_angle = self.calculate_angle(left_hip, left_knee, left_ankle)
            torso_angle = self.calculate_angle(left_shoulder, left_hip, left_knee)
            
            # --- METRICS ---
            velocity = self.calculate_velocity(landmarks)
            angle_deviation = abs(180 - arm_angle) + lift_angle 
            self.efi_score = self.calculate_efi(velocity, angle_deviation)
            self.intensity_class, theme_color = self.classify_intensity(self.efi_score)
            recs = self.get_recommendations(self.intensity_class, self.user_age_group)

            # --- SMART FEEDBACK LOGIC ---
            
            # 1. SQUAT DETECTION (Significant knee bend)
            if knee_angle < 160: 
                if knee_angle < 75:
                     # Check posture
                     self.feedback = VOICE_PROMPTS["squat"]["posture"] if torso_angle < 70 else VOICE_PROMPTS["squat"]["depth"]
                elif knee_angle < 110:
                     self.feedback = VOICE_PROMPTS["squat"]["perfect"]
                else:
                     self.feedback = VOICE_PROMPTS["squat"]["lower"]

            # 2. SHOULDER/ARM DETECTION (Arms lifted)
            elif lift_angle > 20: 
                if lift_angle < 70:
                    self.feedback = VOICE_PROMPTS["shoulder"]["higher"]
                elif lift_angle > 110:
                    self.feedback = VOICE_PROMPTS["shoulder"]["lower"]
                else:
                    if arm_angle < 140:
                        self.feedback = VOICE_PROMPTS["shoulder"]["extend"]
                    else:
                        self.feedback = VOICE_PROMPTS["shoulder"]["perfect"]

            # 3. NECK/POSTURE DETECTION (Default)
            else:
                mid_shoulder_y = (left_shoulder[1] + right_shoulder[1]) / 2
                # Check nose vs shoulder line
                if (mid_shoulder_y - nose[1]) < 0.15: 
                     self.feedback = VOICE_PROMPTS["neck"]["hold"]
                else:
                     self.feedback = VOICE_PROMPTS["neck"]["tuck"]

            # --- RENDER VISUALS ---
            self.drawing.draw_landmarks(image, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS)
            
            # Draw landmark numbers
            for idx, lm in enumerate(landmarks):
                if lm.visibility > 0.5:
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    cv2.circle(image, (cx, cy), 8, (200, 200, 200), -1)
                    cv2.putText(image, str(idx), (cx - 4, cy + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1, cv2.LINE_AA)

            # Data Overlay
            info_text = [
                f"STATUS: {self.feedback}",
                f"EFI SCORE: {int(self.efi_score)}%",
                f"INTENSITY: {self.intensity_class}",
                f"VELOCITY: {velocity:.2f} m/s",
            ]
            self.draw_text_overlay(image, info_text, color=theme_color, start_y=40)

            # Recommendations Overlay
            cv2.rectangle(image, (10, h - 130), (300, h - 10), (0, 0, 0), -1)
            cv2.rectangle(image, (10, h - 130), (300, h - 10), (255, 255, 255), 1)
            
            rec_text = [
                "AI COACH RECOMMENDATION:",
                f"Reps: {recs['reps']}",
                f"Sets: {recs['sets']}",
                f"Tempo: {recs['tempo']}"
            ]
            
            if "warning" in recs:
                rec_text.append(f"WARN: {recs['warning']}")
                rec_color = (0, 0, 255)
            else:
                rec_color = (255, 255, 255)

            for i, line in enumerate(rec_text):
                cv2.putText(image, line, (20, h - 100 + (i * 25)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, rec_color, 1, cv2.LINE_AA)

        else:
            self.feedback = "Waiting for user..."
            cv2.putText(image, self.feedback, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

        return image

analyzer = PoseAnalyzer()

# --- ROUTES ---
@app.get("/api/v1/stream/video_feed")
def video_feed():
    return StreamingResponse(generate_frames(), media_type='multipart/x-mixed-replace; boundary=frame')

@app.websocket("/ws/feedback")
async def ws_feedback(websocket: WebSocket):
    await websocket.accept()
    last_sent = ""
    try:
        while True:
            await asyncio.sleep(1.5)
            if analyzer.feedback != last_sent:
                await websocket.send_text(analyzer.feedback)
                last_sent = analyzer.feedback
    except:
        pass

# --- CAMERA HANDLING ---
def create_error_frame(text):
    img = np.zeros((480, 640, 3), np.uint8)
    cv2.putText(img, text, (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
    return cv2.imencode('.jpg', img)[1].tobytes()

def generate_frames():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened(): cap = cv2.VideoCapture(1)
        
    while True:
        try:
            success, frame = cap.read()
            if not success:
                yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + create_error_frame("Camera Error") + b'\r\n')
                break

            processed = analyzer.process(frame)
            if processed is None: processed = frame
            
            ret, buffer = cv2.imencode('.jpg', processed)
            yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        except:
            pass

@app.get("/api/v1/exercises")
def get_exercises(): return EXERCISES_DB

@app.post("/api/v1/auth/login")
def login(): return {"access_token": "demo", "token_type": "bearer"}

@app.post("/api/v1/auth/signup")
def signup(d: dict): return {"msg": "ok"}

@app.get("/")
def root(): return {"status": "AlignX AI Backend Online"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)