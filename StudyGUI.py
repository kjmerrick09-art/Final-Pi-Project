# Smart Study Assistant
# Keith Merrick, Christian Parker, Angel Aviles 
import subprocess
from tkinter import *
import sys
import os
import RPi.GPIO as GPIO

GREEN = 20
BLUE = 23
RED = 5

GPIO.setmode(GPIO.BCM)

GPIO.setup(GREEN, GPIO.OUT)
GPIO.setup(BLUE, GPIO.OUT)
GPIO.setup(RED, GPIO.OUT)

# Start with all lights off
GPIO.output(GREEN, GPIO.LOW)
GPIO.output(BLUE, GPIO.LOW)
GPIO.output(RED, GPIO.LOW)

class productivityTracker:
    def __init__(self):
        self.window = Tk()
        self.window.geometry("900x500")
        self.window.title("Productive Study Session")

        self.study_seconds = 0
        self.break_seconds = 0
        self.remaining_seconds = 0
        self.study_mode = True
        
        self.camera_process = None
        
        self.create_widgets()
        self.window.mainloop()
        
    def study_light(self):
        GPIO.output(GREEN, GPIO.HIGH)
        GPIO.output(BLUE, GPIO.LOW)
        GPIO.output(RED, GPIO.LOW)

    def break_light(self):
        GPIO.output(GREEN, GPIO.LOW)
        GPIO.output(BLUE, GPIO.HIGH)
        GPIO.output(RED, GPIO.LOW)

    def distraction_light(self):
        GPIO.output(RED, GPIO.HIGH)

    def clear_distraction_light(self):
        GPIO.output(RED, GPIO.LOW)

    def all_lights_off(self):
        GPIO.output(GREEN, GPIO.LOW)
        GPIO.output(BLUE, GPIO.LOW)
        GPIO.output(RED, GPIO.LOW)
    
    def create_widgets(self):
        Label(self.window,text="Productive Study Methods:",
            font=("Arial", 16, "bold")).grid(row=0, column=0,
            sticky=W, padx=10, pady=10)

        self.study_list = Listbox(self.window,
            width=25,height=8,font=("Arial", 12))

        study_methods = ["Pomodoro","Active Recall","Feynman's Technique",
            "Interleaving","Dual Coding","Practice Test"]

        for method in study_methods:
            self.study_list.insert(END, method)

        self.study_list.grid(row=1, column=0, padx=10)
        self.study_list.bind("<<ListboxSelect>>",self.load_method_options)

        self.option_listbox = Listbox(self.window,width=25,height=6,font=("Arial", 12))
        self.option_listbox.grid(row=1, column=1, padx=10)

    def load_method_options(self, event):
        sel = self.study_list.curselection()
        if len(sel) == 0:
            return

        study_index = sel[0]
        self.option_listbox.delete(0, END)

        if study_index == 0:
            options = ["25/5 Standard","50/10 Extended","Custom Timer"]

        elif study_index == 1:
            options = ["Flashcards","Question Bank","Self Quiz"]

        elif study_index == 2:
            options = ["Explain Topic","Teach Concept","Knowledge Check"]

        elif study_index == 3:
            options = ["Mixed Topic Study"]

        elif study_index == 4:
            options = ["Mixed Text with Visuals"]

        else:
            options = ["Custom Practice"]

        for item in options:
            self.option_listbox.insert(END, item)

        self.option_listbox.bind("<<ListboxSelect>>",self.on_option_select)

    def on_option_select(self, event):
        sel = self.option_listbox.curselection()
        if len(sel) == 0:
            return

        option = self.option_listbox.get(sel[0])
        self.topic_label = Label(self.window,text="Study Topic:",font=("Arial", 12))
        self.topic_entry = Entry(self.window,width=30,font=("Arial", 12))
        self.time_label = Label(self.window,text="Study Interval (minutes):",font=("Arial", 12))
        self.time_entry = Entry(self.window,width=30,font=("Arial", 12))
        self.break_label = Label(self.window,text="Break Interval (minutes):",font=("Arial", 12))
        self.break_entry = Entry(self.window,width=30,font=("Arial", 12))

        self.topic_label.grid(row=4, column=0, sticky=W, padx=10, pady=5)
        self.topic_entry.grid(row=4, column=1, padx=10)
        self.time_label.grid(row=5, column=0, sticky=W, padx=10)

        self.time_entry.grid(row=5, column=1)
        self.break_label.grid(row=6, column=0, sticky=W, padx=10)
        self.break_entry.grid(row=6,column=1)

        self.time_entry.delete(0, END)
        self.break_entry.delete(0, END)

        if option == "25/5 Standard":
            self.time_entry.insert(0, "25")
            self.break_entry.insert(0, "5")
        elif option == "50/10 Extended":
            self.time_entry.insert(0, "50")
            self.break_entry.insert(0, "10")
        self.create_session_button = Button(self.window, text="Create Session",
            font=("Arial", 12), command=self.create_session)

        self.create_session_button.grid(row=7, column=1, pady=15)
        self.error_label = Label(self.window, text="", fg="red", font=("Arial",11))
        self.error_label.grid(row=8, column=1, pady=5)
        
    def create_session(self):
        topic = self.topic_entry.get()
        study_time = self.time_entry.get()
        break_time = self.break_entry.get()

        if topic == "":
            self.error_label.config(text="Please enter a study topic.")
            return
    
        if not study_time.isdigit():
            self.error_label.config(text="Study interval must be a positive integer.")
            return

        if not break_time.isdigit():
            self.error_label.config(text="Break interval must be a positive integer.")
            return

        self.topic = topic
        self.study_seconds = int(study_time) * 60
        self.break_seconds = int(break_time) * 60
        self.remaining_seconds = self.study_seconds

        for widget in self.window.winfo_children():
            widget.destroy()

        self.show_session_screen()
    
    def show_session_screen(self):
        Label(self.window,text="Study Session Ready",
            font=("Arial", 22, "bold")).pack(pady=20)

        Label(self.window,text=f"Topic: {self.topic}",
            font=("Arial", 16)).pack(pady=10)

        self.mode_label = Label(
            self.window,text="STUDY SESSION",
            font=("Arial", 18, "bold"),fg="green")
        
        self.mode_label.pack(pady=10)
        self.timer_label = Label(self.window,
            text=self.format_time(self.remaining_seconds),
            font=("Arial", 30, "bold"))
        
        self.timer_label.pack(pady=20)
        self.start_button = Button(self.window,text="Start Session",
            font=("Arial", 14),command=self.start_timer)
        self.start_button.pack(pady=10)
        
        self.distraction_label = Label(
        self.window, text="Distractions: 0",
        font=("Arial", 14), fg="red")

        self.distraction_label.pack(pady=5)
        
    def update_distraction_count(self):
        if os.path.exists("distractions.txt"):
            file = open("distractions.txt", "r")
            count = file.read().strip()
            file.close()
            if count == "":
                count = "0"

            self.distraction_label.config(
            text=f"Distractions: {count}")
        self.window.after(
        500, self.update_distraction_count)
        
    def start_camera(self):
        if self.camera_process is None:
            self.camera_process = subprocess.Popen(
            [sys.executable, "cameraGUIcode.py"])
        self.study_light()

    def stop_camera(self):
        if self.camera_process:
            self.camera_process.terminate()
            self.camera_process = None
        self.break_light()
        
       
    def format_time(self, seconds):
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes:02d}:{secs:02d}"

    def start_timer(self):
        self.start_button.config(state=DISABLED)
        self.update_distraction_count()
        self.study_mode = True
        self.countdown()        

        with open("distractions.txt", "w") as file:
            file.write("0")
        self.start_camera()
        
    def show_recap(self):
        distractions = 0
        if os.path.exists("distractions.txt"):
            file = open("distractions.txt", "r")
            count = file.read().strip()
            file.close()
            if count.isdigit():
                distractions = int(count)

        score = max(0,100 - distractions * 5)
        for widget in self.window.winfo_children():
            widget.destroy()

        Label(self.window, text="SESSION COMPLETE",
        font=("Arial", 24, "bold")).pack(pady=20)

        Label(self.window, text=f"Topic: {self.topic}",
        font=("Arial", 16)).pack(pady=10)

        Label(self.window,
        text=f"Study Time: {self.study_seconds // 60} Minutes",
        font=("Arial", 16)).pack(pady=10)

        Label(self.window,
        text=f"Break Time: {self.break_seconds // 60} Minutes",
        font=("Arial", 16)).pack(pady=10)

        Label(self.window,text=f"Distractions: {distractions}",
        font=("Arial", 16)).pack(pady=10)

        Label(self.window,text=f"Focus Score: {score}%",
        font=("Arial", 18, "bold")).pack(pady=10)

        Button(self.window, text="Exit", font=("Arial", 12),
        command=self.on_closing).pack(pady=20)

    def countdown(self):
        self.timer_label.config(
            text=self.format_time(self.remaining_seconds))
        if self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            self.window.after(1000, self.countdown)

        else:
            if self.study_mode:
                self.study_mode = False
                self.mode_label.config(text="BREAK TIME", fg="blue")
                self.break_light()
                self.remaining_seconds = (self.break_seconds)
                self.stop_camera()
                self.countdown()
                
            else:
                self.mode_label.config(text="SESSION COMPLETE", fg="purple")
                self.all_lights_off()
                self.show_recap()
           
product = productivityTracker()
