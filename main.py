#!/usr/bin/env python3
"""
Pomodoro Timer Mobile App
A cross-platform mobile application built with Kivy for productivity timing.
Features work/rest cycles, customizable times, long breaks, and persistent settings.
"""

import json
import os
from datetime import datetime, timedelta
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.slider import Slider
from kivy.uix.switch import Switch
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.utils import platform
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.uix.popup import Popup

# Handle vibration and notifications for mobile platforms
try:
    if platform == 'android':
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Context = autoclass('android.content.Context')
        Vibrator = autoclass('android.os.Vibrator')
        NotificationManager = autoclass('android.app.NotificationManager')
        NotificationBuilder = autoclass('android.app.Notification$Builder')
        Intent = autoclass('android.content.Intent')
        PendingIntent = autoclass('android.app.PendingIntent')
except ImportError:
    Logger.info("PomodoroTimer: Android services not available")

# Cross-platform notification handling
try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    Logger.info("PomodoroTimer: Plyer not available for notifications")


class TimerScreen(Screen):
    """Main timer screen with countdown display and control buttons."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.build_ui()
        
    def build_ui(self):
        """Build the main timer interface."""
        main_layout = BoxLayout(orientation='vertical', spacing=dp(20), padding=dp(20))
        
        # Status label (Work/Break/Long Break)
        self.status_label = Label(
            text='Ready to Start',
            font_size=dp(24),
            size_hint_y=0.1,
            color=(0.2, 0.6, 0.9, 1)
        )
        main_layout.add_widget(self.status_label)
        
        # Timer display
        self.timer_label = Label(
            text='25:00',
            font_size=dp(72),
            size_hint_y=0.4,
            color=(1, 1, 1, 1)
        )
        main_layout.add_widget(self.timer_label)
        
        # Progress info
        self.progress_label = Label(
            text='Cycle 1 of 4',
            font_size=dp(18),
            size_hint_y=0.1,
            color=(0.7, 0.7, 0.7, 1)
        )
        main_layout.add_widget(self.progress_label)
        
        # Control buttons
        button_layout = GridLayout(cols=3, spacing=dp(10), size_hint_y=0.2)
        
        self.start_button = Button(
            text='Start',
            background_color=(0.2, 0.8, 0.2, 1),
            font_size=dp(18)
        )
        self.start_button.bind(on_press=self.toggle_timer)
        
        self.reset_button = Button(
            text='Reset',
            background_color=(0.8, 0.4, 0.2, 1),
            font_size=dp(18)
        )
        self.reset_button.bind(on_press=self.reset_timer)
        
        self.settings_button = Button(
            text='Settings',
            background_color=(0.4, 0.4, 0.8, 1),
            font_size=dp(18)
        )
        self.settings_button.bind(on_press=self.go_to_settings)
        
        button_layout.add_widget(self.start_button)
        button_layout.add_widget(self.reset_button)
        button_layout.add_widget(self.settings_button)
        
        main_layout.add_widget(button_layout)
        self.add_widget(main_layout)
    
    def set_app_reference(self, app):
        """Set reference to the main app for accessing timer logic."""
        self.app = app
        self.update_display()
    
    def toggle_timer(self, instance):
        """Start or pause the timer."""
        if self.app:
            if self.app.is_running:
                self.app.pause_timer()
                self.start_button.text = 'Resume'
                self.start_button.background_color = (0.8, 0.8, 0.2, 1)
            else:
                self.app.start_timer()
                self.start_button.text = 'Pause'
                self.start_button.background_color = (0.8, 0.2, 0.2, 1)
    
    def reset_timer(self, instance):
        """Reset the timer to initial state."""
        if self.app:
            self.app.reset_timer()
            self.start_button.text = 'Start'
            self.start_button.background_color = (0.2, 0.8, 0.2, 1)
            self.update_display()
    
    def go_to_settings(self, instance):
        """Switch to settings screen."""
        if self.app and hasattr(self.app.root, 'current'):
            self.app.root.current = 'settings'
    
    def update_display(self):
        """Update the timer display and status."""
        if not self.app:
            return
            
        # Update timer display
        minutes = self.app.time_remaining // 60
        seconds = self.app.time_remaining % 60
        self.timer_label.text = f'{minutes:02d}:{seconds:02d}'
        
        # Update status
        if self.app.current_session == 'work':
            self.status_label.text = 'Work Session'
            self.status_label.color = (0.8, 0.2, 0.2, 1)
        elif self.app.current_session == 'break':
            self.status_label.text = 'Short Break'
            self.status_label.color = (0.2, 0.8, 0.2, 1)
        elif self.app.current_session == 'long_break':
            self.status_label.text = 'Long Break'
            self.status_label.color = (0.2, 0.6, 0.9, 1)
        else:
            self.status_label.text = 'Ready to Start'
            self.status_label.color = (0.7, 0.7, 0.7, 1)
        
        # Update progress
        total_cycles = self.app.settings['repeat_count']
        current_cycle = self.app.current_cycle
        self.progress_label.text = f'Cycle {current_cycle} of {total_cycles}'


class SettingsScreen(Screen):
    """Settings screen for configuring timer parameters."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.build_ui()
        
    def build_ui(self):
        """Build the settings interface."""
        main_layout = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(20))
        
        # Title
        title = Label(
            text='Settings',
            font_size=dp(32),
            size_hint_y=0.1,
            color=(0.2, 0.6, 0.9, 1)
        )
        main_layout.add_widget(title)
        
        # Settings container
        settings_layout = BoxLayout(orientation='vertical', spacing=dp(15))
        
        # Work time setting
        work_layout = self.create_slider_setting(
            'Work Time (minutes)', 'work_time', 1, 60, 25
        )
        settings_layout.add_widget(work_layout)
        
        # Break time setting
        break_layout = self.create_slider_setting(
            'Break Time (minutes)', 'break_time', 1, 30, 5
        )
        settings_layout.add_widget(break_layout)
        
        # Long break time setting
        long_break_layout = self.create_slider_setting(
            'Long Break (minutes)', 'long_break_time', 1, 60, 15
        )
        settings_layout.add_widget(long_break_layout)
        
        # Repeat count setting
        repeat_layout = self.create_slider_setting(
            'Cycle Repeats', 'repeat_count', 1, 20, 4
        )
        settings_layout.add_widget(repeat_layout)
        
        # Long break toggle
        long_break_toggle_layout = BoxLayout(orientation='horizontal', size_hint_y=0.1)
        long_break_label = Label(text='Enable Long Break every 4 cycles', size_hint_x=0.7)
        self.long_break_switch = Switch(active=True, size_hint_x=0.3)
        self.long_break_switch.bind(active=self.on_long_break_toggle)
        long_break_toggle_layout.add_widget(long_break_label)
        long_break_toggle_layout.add_widget(self.long_break_switch)
        settings_layout.add_widget(long_break_toggle_layout)
        
        main_layout.add_widget(settings_layout)
        
        # Back button
        back_button = Button(
            text='Back to Timer',
            size_hint_y=0.1,
            background_color=(0.2, 0.8, 0.2, 1),
            font_size=dp(18)
        )
        back_button.bind(on_press=self.go_back)
        main_layout.add_widget(back_button)
        
        self.add_widget(main_layout)
    
    def create_slider_setting(self, label_text, setting_key, min_val, max_val, default_val):
        """Create a slider setting with label and value display."""
        layout = BoxLayout(orientation='horizontal', size_hint_y=0.1)
        
        # Label
        label = Label(text=label_text, size_hint_x=0.4, text_size=(None, None))
        layout.add_widget(label)
        
        # Slider
        slider = Slider(
            min=min_val, max=max_val, value=default_val, step=1,
            size_hint_x=0.4
        )
        slider.setting_key = setting_key
        slider.bind(value=self.on_slider_change)
        layout.add_widget(slider)
        
        # Value label
        value_label = Label(text=str(int(default_val)), size_hint_x=0.2)
        slider.value_label = value_label
        layout.add_widget(value_label)
        
        # Store reference for later updates
        setattr(self, f'{setting_key}_slider', slider)
        
        return layout
    
    def on_slider_change(self, instance, value):
        """Handle slider value changes."""
        instance.value_label.text = str(int(value))
        if self.app:
            self.app.settings[instance.setting_key] = int(value)
            self.app.save_settings()
    
    def on_long_break_toggle(self, instance, value):
        """Handle long break toggle changes."""
        if self.app:
            self.app.settings['enable_long_break'] = value
            self.app.save_settings()
    
    def set_app_reference(self, app):
        """Set reference to the main app and load current settings."""
        self.app = app
        self.load_current_settings()
    
    def load_current_settings(self):
        """Load current settings into the UI."""
        if not self.app:
            return
            
        settings = self.app.settings
        
        # Update sliders
        self.work_time_slider.value = settings['work_time']
        self.break_time_slider.value = settings['break_time']
        self.long_break_time_slider.value = settings['long_break_time']
        self.repeat_count_slider.value = settings['repeat_count']
        
        # Update switch
        self.long_break_switch.active = settings['enable_long_break']
    
    def go_back(self, instance):
        """Return to timer screen."""
        if self.app and hasattr(self.app.root, 'current'):
            self.app.root.current = 'timer'


class PomodoroTimerApp(App):
    """Main application class for the Pomodoro Timer."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "Pomodoro Timer"
        
        # Timer state
        self.is_running = False
        self.time_remaining = 0
        self.current_session = 'work'  # 'work', 'break', 'long_break'
        self.current_cycle = 1
        self.completed_cycles = 0
        
        # Timer event
        self.timer_event = None
        
        # Default settings
        self.settings = {
            'work_time': 25,
            'break_time': 5,
            'long_break_time': 15,
            'repeat_count': 4,
            'enable_long_break': True
        }
        
        # Load settings and initialize timer
        self.load_settings()
        self.reset_timer()
        
        # Load notification sound
        self.notification_sound = None
        self.load_notification_sound()
    
    def build(self):
        """Build the app interface."""
        # Create screen manager
        sm = ScreenManager()
        
        # Create screens
        self.timer_screen = TimerScreen(name='timer')
        self.settings_screen = SettingsScreen(name='settings')
        
        # Add screens to manager
        sm.add_widget(self.timer_screen)
        sm.add_widget(self.settings_screen)
        
        # Set app references
        self.timer_screen.set_app_reference(self)
        self.settings_screen.set_app_reference(self)
        
        return sm
    
    def load_settings(self):
        """Load settings from persistent storage."""
        settings_file = os.path.join(self.user_data_dir, 'settings.json')
        try:
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    saved_settings = json.load(f)
                    self.settings.update(saved_settings)
                Logger.info("PomodoroTimer: Settings loaded successfully")
        except Exception as e:
            Logger.error(f"PomodoroTimer: Error loading settings: {e}")
    
    def save_settings(self):
        """Save settings to persistent storage."""
        settings_file = os.path.join(self.user_data_dir, 'settings.json')
        try:
            os.makedirs(os.path.dirname(settings_file), exist_ok=True)
            with open(settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
            Logger.info("PomodoroTimer: Settings saved successfully")
        except Exception as e:
            Logger.error(f"PomodoroTimer: Error saving settings: {e}")
    
    def load_notification_sound(self):
        """Load notification sound file."""
        # Try to load a built-in sound or create a simple beep
        try:
            # You can add a sound file to your app's directory
            sound_path = 'notification.wav'
            if os.path.exists(sound_path):
                self.notification_sound = SoundLoader.load(sound_path)
            Logger.info("PomodoroTimer: Notification sound loaded")
        except Exception as e:
            Logger.warning(f"PomodoroTimer: Could not load notification sound: {e}")
    
    def start_timer(self):
        """Start or resume the timer."""
        if not self.is_running:
            self.is_running = True
            self.timer_event = Clock.schedule_interval(self.update_timer, 1.0)
            Logger.info("PomodoroTimer: Timer started")
    
    def pause_timer(self):
        """Pause the timer."""
        if self.is_running:
            self.is_running = False
            if self.timer_event:
                self.timer_event.cancel()
                self.timer_event = None
            Logger.info("PomodoroTimer: Timer paused")
    
    def reset_timer(self):
        """Reset the timer to initial state."""
        self.pause_timer()
        self.current_session = 'work'
        self.current_cycle = 1
        self.completed_cycles = 0
        self.time_remaining = self.settings['work_time'] * 60
        
        if hasattr(self, 'timer_screen'):
            self.timer_screen.update_display()
        
        Logger.info("PomodoroTimer: Timer reset")
    
    def update_timer(self, dt):
        """Update timer countdown (called every second)."""
        if self.time_remaining > 0:
            self.time_remaining -= 1
            self.timer_screen.update_display()
        else:
            # Session completed
            self.session_completed()
        
        return True  # Continue scheduling
    
    def session_completed(self):
        """Handle session completion and transition to next session."""
        self.play_notification()
        
        if self.current_session == 'work':
            self.completed_cycles += 1
            
            # Check if we need a long break
            if (self.settings['enable_long_break'] and 
                self.completed_cycles % 4 == 0 and 
                self.completed_cycles < self.settings['repeat_count']):
                self.start_long_break()
            elif self.completed_cycles < self.settings['repeat_count']:
                self.start_break()
            else:
                # All cycles completed, restart
                self.restart_cycles()
        else:
            # Break completed, start next work session
            if self.completed_cycles < self.settings['repeat_count']:
                self.current_cycle = self.completed_cycles + 1
                self.start_work_session()
            else:
                # All cycles completed, restart
                self.restart_cycles()
    
    def start_work_session(self):
        """Start a work session."""
        self.current_session = 'work'
        self.time_remaining = self.settings['work_time'] * 60
        self.timer_screen.update_display()
        Logger.info(f"PomodoroTimer: Started work session {self.current_cycle}")
    
    def start_break(self):
        """Start a short break."""
        self.current_session = 'break'
        self.time_remaining = self.settings['break_time'] * 60
        self.timer_screen.update_display()
        Logger.info("PomodoroTimer: Started short break")
    
    def start_long_break(self):
        """Start a long break."""
        self.current_session = 'long_break'
        self.time_remaining = self.settings['long_break_time'] * 60
        self.timer_screen.update_display()
        Logger.info("PomodoroTimer: Started long break")
    
    def restart_cycles(self):
        """Restart the cycle sequence."""
        self.pause_timer()
        self.completed_cycles = 0
        self.current_cycle = 1
        self.start_work_session()
        Logger.info("PomodoroTimer: Cycles restarted")
    
    def play_notification(self):
        """Play notification sound and vibrate if available."""
        # Play sound
        if self.notification_sound:
            self.notification_sound.play()
        
        # Show notification
        self.show_notification()
        
        # Vibrate on Android
        try:
            if platform == 'android':
                activity = PythonActivity.mActivity
                vibrator = activity.getSystemService(Context.VIBRATOR_SERVICE)
                vibrator.vibrate(500)  # Vibrate for 500ms
        except Exception as e:
            Logger.info(f"PomodoroTimer: Vibration not available: {e}")
        
        Logger.info("PomodoroTimer: Notification played")
    
    def show_notification(self):
        """Show system notification."""
        try:
            if PLYER_AVAILABLE:
                if self.current_session == 'work':
                    title = "Break Time!"
                    message = f"Work session {self.current_cycle} completed. Time for a break!"
                elif self.current_session == 'break':
                    title = "Work Time!"
                    message = f"Break over! Starting work session {self.current_cycle + 1}."
                elif self.current_session == 'long_break':
                    title = "Work Time!"
                    message = "Long break over! Ready for more productive work."
                else:
                    title = "Pomodoro Timer"
                    message = "Session completed!"
                
                notification.notify(
                    title=title,
                    message=message,
                    app_name="Pomodoro Timer",
                    timeout=10
                )
        except Exception as e:
            Logger.warning(f"PomodoroTimer: Could not show notification: {e}")
    
    def on_start(self):
        """Called when the app starts."""
        # Request permissions on Android
        if platform == 'android':
            self.request_android_permissions()
    
    def request_android_permissions(self):
        """Request necessary Android permissions."""
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([
                Permission.VIBRATE,
                Permission.WAKE_LOCK,
                Permission.FOREGROUND_SERVICE
            ])
        except Exception as e:
            Logger.info(f"PomodoroTimer: Could not request permissions: {e}")
    
    def on_pause(self):
        """Handle app pause (when switching to another app)."""
        # App continues running in background
        return True
    
    def on_resume(self):
        """Handle app resume."""
        # Update display when returning to app
        if hasattr(self, 'timer_screen'):
            self.timer_screen.update_display()


if __name__ == '__main__':
    PomodoroTimerApp().run()