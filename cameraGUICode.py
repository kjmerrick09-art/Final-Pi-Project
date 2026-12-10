import cv2
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from picamera2 import Picamera2
import time
import RPi.GPIO as GPIO

RED = 22
GPIO.setmode(GPIO.BCM)
GPIO.setup(RED, GPIO.OUT)

#an importnat limitation is that it struggles with glasses, but by the time i figured that out, i had already finished too much of it.
class EyeTrackerGUI:
    def __init__(self, window, window_title):
        self.window = window
        self.window.title(window_title)
        self.window.geometry("800x650")
        self.window.configure(bg="#1e1e1e")
        
        #this will load haar cascades, which is already pre trained
        self.face_cascade=cv2.CascadeClassifier("/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml")
        self.eye_cascade=cv2.CascadeClassifier("/usr/share/opencv4/haarcascades/haarcascade_eye.xml")
        
        #this will initialize camera module 3
        self.picam2=Picamera2()
        config=self.picam2.create_preview_configuration(main={"format":"RGB888","size":(640,480)})
        self.picam2.configure(config)
        self.picam2.start()
        
        #initialize variables for tracking attention
        self.looking_away_start_time = None
        self.warning_limit = 1.5 #triggers alert after 1.5 seconds
        
        self.look_away_count = 0
        self.distraction_active = False
        
        self.setup_ui()
        
        self.update_frame()
        self.window.mainloop()
        
        
    def setup_ui(self):
    #alert banner
        self.alert_label = tk.Label(
            self.window,
            text = "Monitoring Attention",
            font = ("Arial", 16),
            bg = "#2e7d32",
            fg = "white",
            pady = 10
            )
        self.alert_label.pack(fill=tk.X)

        # Video Canvas Feed
        self.canvas = tk.Canvas(self.window, width=640, height=480, bg="black", highlightthickness=0)
        self.canvas.pack(pady=15)

        # Bottom Status Bar
        self.status_label = tk.Label(
            self.window, 
            text="Status: Looking at Screen", 
            font=("Arial", 12), 
            bg="#1e1e1e", 
            fg="#aaaaaa"
        )
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, pady=5)

    def update_frame(self):
        frame=self.picam2.capture_array()
        if frame is not None:
            
            #Flips image to look like a mirror
            frame=cv2.flip(frame,1)
            gray=cv2.cvtColor(frame,cv2.COLOR_RGB2GRAY)            
            # detect Faces
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)
            
            eyes_found = False
            
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                
                roi_gray = gray[y:y+h, x:x+w]
                roi_color = frame[y:y+h, x:x+w]
                
                # Detect Eyes specifically within the bounded face region
                eyes = self.eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=10)
                
                if len(eyes) > 0:
                    eyes_found = True
                    for (ex, ey, ew, eh) in eyes:
                        cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 2)

            # verifies attention
            if not eyes_found:
                # if eyes arent visible, start timer
                if self.looking_away_start_time is None:
                    self.looking_away_start_time = time.time()
                else:
                    duration = time.time() - self.looking_away_start_time
                    if duration >= self.warning_limit:
                        if not self.distraction_active:
                            self.look_away_count += 1
                            GPIO.output(RED, GPIO.HIGH)
                            with open("distractions.txt", "w") as file:
                                file.write(str(self.look_away_count))
                                
                            self.distraction_active = True
                        self.trigger_warning(f"WARNING: LOOK AWAY DETECTED ({duration:.1f}s)")
            else:
                self.looking_away_start_time = None
                self.distraction_active = False
                GPIO.output(RED, GPIO.LOW)
                self.clear_warning()

            # render camera input to tkinter canvas
            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=img)
            self.canvas.imgtk = imgtk
            self.canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)

        # schdules the next evaluation of the loopnin 15 milliserconds
        self.window.after(15, self.update_frame)

    def trigger_warning(self, message):
        self.alert_label.config(bg="#c62828", text=message)
        self.status_label.config(text="Distracted", fg="#ff8a80")

    def clear_warning(self):
        self.alert_label.config(bg="#2e7d32", text="Monitoring Attention")
        self.status_label.config(text="Looking at Screen", fg="#aaaaaa")

    def __del__(self):
        # clears resources after exiting the program
        if hasattr(self,"picam2"):
            self.picam2.stop()

# runs the program
if __name__ == "__main__":
    root = tk.Tk()
    app = EyeTrackerGUI(root, "Pi Camera Module 3 - Attention Monitor")
