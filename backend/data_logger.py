import csv
import threading
import queue
import os
from datetime import datetime
import time
from PyQt5 import QtWidgets
from PyQt5.QtCore import pyqtSignal, Qt

class DataLogger(QtWidgets.QPushButton):
    state_changed = pyqtSignal(bool)
    
    def __init__(self, transducers_list, thermocouples_list, loadcells_list, devices_list, width = 194, height = 100, parent=None, path="GG_Test/data"):
        super().__init__(parent)  # Initialize the QPushButton parent class
        self.path = path
        self.log_queue = queue.Queue()
        self.running = True
        self._transducers = transducers_list
        self._thermocouples = thermocouples_list
        self._loadcells = loadcells_list
        self._devices = devices_list
        self.high_speed_mode = False  # Track current mode
        self.base_name = "start"

        # Create layout for the button and the filename textbox
        self.button_layout = QtWidgets.QVBoxLayout(self)
        
        # Create label for the textbox
        self.filename_label = QtWidgets.QLabel("LOG FILE", self)
        self.filename_label.setStyleSheet("color: white; font-weight: bold;")
        
        # Create the filename textbox
        self.filename_textbox = QtWidgets.QLineEdit(self)
        self.filename_textbox.setText(self.base_name)
        self.filename_textbox.setStyleSheet("background: #101c30; color: white; padding: 4px; border: 1px solid #536880; border-radius: 4px;")

        # Configure Button Display
        self.setFixedHeight(height) 
        self.setFixedWidth(width) 

        # Create a widget for the button text
        self.button_text = QtWidgets.QLabel("Logging speed   •   Low", self)
        self.button_text.setAlignment(Qt.AlignCenter)
        self.button_text.setStyleSheet("color: white; font-weight: bold;")
        
        # Add widgets to layout
        self.button_layout.addWidget(self.filename_label)
        self.button_layout.addWidget(self.filename_textbox)
        self.button_layout.addWidget(self.button_text)
        self.button_layout.setContentsMargins(12, 8, 12, 8)
        self.button_layout.setSpacing(4)

        # Set initial color
        self.update_button_style()

        # Connect the button click to toggle function
        self.clicked.connect(self.toggle_sample_rate)

        # Create a new log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if self.high_speed_mode:
            mode_str = "high"
        else:
            mode_str = "low"
        self.filename = f"{self.path}/{self.base_name}_{mode_str}_{timestamp}.csv"
        print(f"Creating new log file: {self.filename}")
        
        # Reference to the timer (to be set from main window)
        self.reading_timer = None

        # Create CSV file and write header if it doesn't exist
        if not os.path.exists(self.filename):
            os.makedirs(os.path.dirname(self.filename), exist_ok=True)  # Create directory if needed
            with open(self.filename, mode='w', newline='') as file:
                entry = ["Timestamp"]
                for transducer in self._transducers:
                    entry.append(f"{transducer.name} Pressure")
                for thermocouple in self._thermocouples:
                    entry.append(f"{thermocouple.name} Temperature")
                for loadcell in self._loadcells:
                    entry.append(f"{loadcell.name} Load")
                for device in self._devices:
                    entry.append(f"{device.name} State")
                writer = csv.writer(file)
                writer.writerow(entry)

        # Start the background thread to handle writing to the CSV
        self.thread = threading.Thread(target=self._process_queue)
        self.thread.daemon = False  # Make thread daemon so it exits when main program exits
        self.thread.start()
    
    def set_timer(self, timer):
        """Set reference to the pressure timer"""
        self.reading_timer = timer
    
    def toggle_sample_rate(self):
        """Toggle between high speed (10ms) and low speed (500ms) and create a new log file"""
        if not self.reading_timer:
            return
        
        # Stop the current logging thread (going to make a new one for new file)
        self.running = False             # <- Set this before join
        if self.thread.is_alive():
            self.thread.join()           # Wait for thread to finish processing remaining data
        
        # Toggle the speed
        if self.high_speed_mode:
            # Switch to low speed
            mode_str = "low"
            self.reading_timer.stop()
            print("Setting timer interval to 500ms")
            self.reading_timer.setInterval(500)
            self.reading_timer.start()
            self.button_text.setText("Logging speed   •   Low")
            self.high_speed_mode = False
        else:
            # Switch to high speed
            mode_str = "high"
            self.reading_timer.stop()
            print("Setting timer interval to 10ms")
            self.reading_timer.setInterval(10)
            self.reading_timer.start()
            self.button_text.setText("Logging speed   •   High")
            self.high_speed_mode = True

        # Setup the new file

        # Get the base name from the textbox
        self.base_name = self.filename_textbox.text()
        if not self.base_name:  # If empty, use default
            self.base_name = "log"
            self.filename_textbox.setText(self.base_name)
        
        # Create a new log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Create new filename with timestamp and mode
        new_filename = f"{self.path}/{self.base_name}_{mode_str}_{timestamp}.csv"
        print(f"Creating new log file: {new_filename}")
        
        # Create the new file with headers
        if not os.path.exists(self.path):
            os.makedirs(self.path, exist_ok=True)
        
        with open(new_filename, mode='w', newline='') as file:
            entry = ["Timestamp"]
            for transducer in self._transducers:
                entry.append(f"{transducer.name} Pressure")
            for thermocouple in self._thermocouples:
                entry.append(f"{thermocouple.name} Temperature")
            for loadcell in self._loadcells:
                entry.append(f"{loadcell.name} Load")
            for device in self._devices:
                entry.append(f"{device.name} State")
            writer = csv.writer(file)
            writer.writerow(entry)
        
        # Update the filename to use for future logging
        self.filename = new_filename
        
        self.running = True  # Restart logging
        # Start the background thread to handle writing to the CSV
        self.thread = threading.Thread(target=self._process_queue)
        self.thread.daemon = False  # Make thread daemon so it exits when main program exits
        self.thread.start()

        # Update button color
        self.update_button_style()
        
        # Emit signal with current state
        self.state_changed.emit(self.high_speed_mode)

    def log_data(self):
        """Put the log data in the queue for the background thread to process."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        entry = [timestamp]
        for transducer in self._transducers:
            entry.append(transducer.pressure)
        for thermocouple in self._thermocouples:
            entry.append(thermocouple.temperature)
        for loadcell in self._loadcells:
            entry.append(loadcell.load)
        for device in self._devices:
            entry.append(device.valve_open)
        self.log_queue.put(entry)

    def _process_queue(self):
        """Background thread function to process the queue and write to the CSV file."""
        try:
            with open(self.filename, mode='a', newline='') as file:
                writer = csv.writer(file)

                buffer = []
                last_flush = time.time()

                while self.running or not self.log_queue.empty():
                    try:
                        # Block until data arrives (timeout to allow clean shutdown)
                        data = self.log_queue.get(timeout = 0.1)
                        buffer.append(data)
                        self.log_queue.task_done()

                        # Write in batches of 100 rows
                        if buffer and (len(buffer) >= 100 or time.time() - last_flush >= 1.0):
                            print("Buffer dump")
                            writer.writerows(buffer)
                            file.flush()
                            # Optional: force sync to disk (safe but slower)
                            # os.fsync(file.fileno())
                            buffer.clear()
                            last_flush = time.time()

                    except queue.Empty:
                        # If idle, flush what we have every second
                        print("Idle...")
                        if buffer and time.time() - last_flush > 1.0:
                            writer.writerows(buffer)
                            file.flush()
                            # Force sync to disk (safe but slower)
                            os.fsync(file.fileno())
                            buffer.clear()
                            last_flush = time.time()

                # Final flush before exit
                writer.writerows(buffer)
                file.flush()
                os.fsync(file.fileno())
                buffer.clear()
                print("Data Logger thread exiting gracefully.")

        except Exception as e:
            print(f"Error writing to log file: {e}")
            time.sleep(1)  # Prevent CPU spinning on persistent errors


    def stop(self):
        """Stop the logging and gracefully shut down the background thread."""
        print("Terminating Data Logger")
        self.running = False
        if self.thread.is_alive():
            self.thread.join()  # Wait for the thread with timeout

    def update_button_style(self):
        background = "#146354" if self.high_speed_mode else "#203651"
        self.setStyleSheet("""
            QPushButton {background: %s; border-radius: 7px; font-size: 12px;}
            QPushButton:hover {border: 1px solid #89b6db;}
            QPushButton:pressed {border: 2px solid white;}
        """ % background)
