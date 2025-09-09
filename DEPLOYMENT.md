# Advanced Deployment Guide

## Pre-Build Checklist

Before building your Pomodoro Timer app for production, run through this comprehensive checklist:

### 1. Test Application Locally
```bash
# Run the test suite
python test_app.py

# Test the app manually
python main.py
```

### 2. Generate Notification Sound (Optional)
```bash
# If you want a custom notification sound
python create_sound.py
# This creates notification.wav
```

### 3. Customize App Identity
Edit `buildozer.spec` and update:
- `title = Your App Name`
- `package.name = your_app_name`
- `package.domain = com.yourcompany`
- Add your app icon: `icon.filename = %(source.dir)s/icon.png`

## Android Production Build

### Setup Signing Key
```bash
# Generate a keystore for signing
keytool -genkey -v -keystore pomodoro-release-key.keystore -alias pomodoro -keyalg RSA -keysize 2048 -validity 10000

# Add to buildozer.spec:
# [app]
# android.release_artifact = aab  # or apk
# 
# [buildozer]
# android.release_artifact = aab
# android.keystore = %(source.dir)s/pomodoro-release-key.keystore
# android.keyalias = pomodoro
# android.keypass = your_key_password
# android.storepass = your_store_password
```

### Build Production APK/AAB
```bash
# Clean previous builds
buildozer android clean

# Build release version
buildozer android release

# The signed APK/AAB will be in bin/
```

### Upload to Google Play Store

1. **Create Google Play Developer Account** ($25 one-time fee)

2. **Prepare Store Listing:**
   - App title: "Pomodoro Timer - Focus & Productivity"
   - Short description (80 chars): "Simple, effective Pomodoro timer for better focus and productivity"
   - Full description (4000 chars max): Write compelling copy highlighting features
   - Screenshots: At least 2 phone screenshots, optional tablet screenshots
   - Feature graphic: 1024 x 500px promotional image
   - App icon: 512 x 512px high-res version

3. **Upload APK/AAB:**
   - Go to Play Console → Your App → Production
   - Create new release
   - Upload APK or AAB file
   - Add release notes

4. **Content Rating:**
   - Complete content rating questionnaire
   - Pomodoro timer should get "Everyone" rating

5. **Pricing & Distribution:**
   - Set as free app
   - Select countries for distribution
   - Confirm content guidelines compliance

## iOS Production Build

### Prerequisites
- macOS with latest Xcode
- Apple Developer Account ($99/year)
- Development certificates and provisioning profiles

### Build Steps
```bash
# Make sure build script is executable
chmod +x build_ios.sh

# Run iOS build
./build_ios.sh
```

### Xcode Configuration

1. **Open Project:** `ios_build/PomodoroTimer-ios/PomodoroTimer.xcodeproj`

2. **Configure Signing:**
   - Select project → Signing & Capabilities
   - Team: Select your development team
   - Bundle Identifier: `com.yourcompany.pomodoro-timer`

3. **Add Capabilities (if needed):**
   - Background Processing: For background timer execution
   - Push Notifications: If implementing push notifications

4. **Configure App Info:**
   - Display Name: "Pomodoro Timer"
   - Version: 1.0
   - Build: 1

5. **Add App Icon:**
   - Create AppIcon.appiconset with required sizes
   - Place in `Images.xcassets`

### App Store Submission

1. **Archive Build:**
   - Product → Archive
   - Distribute App → App Store Connect

2. **App Store Connect:**
   - Complete app information
   - Upload screenshots (required sizes for iPhone/iPad)
   - Set pricing (free)
   - Submit for review

## Advanced Features Implementation

### Background Processing

#### Android
The app uses `WAKE_LOCK` permission to keep timer running. For better background execution:

1. **Add to buildozer.spec:**
```ini
android.permissions = VIBRATE, WAKE_LOCK, FOREGROUND_SERVICE, WAKE_LOCK
android.services = PomodoroService:service.py
```

2. **Create service.py:**
```python
from kivy.logger import Logger
from kivy.clock import Clock
import time

def start_service():
    Logger.info("PomodoroService: Background service started")
    # Service logic here
```

#### iOS
iOS automatically handles background execution for apps. Configure in Xcode:
- Background Modes capability
- Select "Background processing"

### Push Notifications

#### Android Implementation
```python
# Add to main.py
try:
    from plyer import notification
    
    def show_notification(title, message):
        notification.notify(
            title=title,
            message=message,
            app_name='Pomodoro Timer',
            timeout=10
        )
except ImportError:
    def show_notification(title, message):
        Logger.info(f"Notification: {title} - {message}")
```

#### iOS Implementation
Requires additional setup in Xcode and Apple Developer Console for push notifications.

### Analytics Integration

Add basic analytics to track usage:

```python
# Add to main.py
import json
from datetime import datetime

class Analytics:
    def __init__(self, app):
        self.app = app
        self.events = []
    
    def track_event(self, event_name, properties=None):
        event = {
            'event': event_name,
            'timestamp': datetime.now().isoformat(),
            'properties': properties or {}
        }
        self.events.append(event)
        
        # Save to file (implement data protection)
        self.save_events()
    
    def save_events(self):
        analytics_file = os.path.join(self.app.user_data_dir, 'analytics.json')
        try:
            with open(analytics_file, 'w') as f:
                json.dump(self.events[-100:], f)  # Keep last 100 events
        except Exception as e:
            Logger.error(f"Analytics: Could not save events - {e}")

# Usage in app:
# self.analytics = Analytics(self)
# self.analytics.track_event('timer_started', {'session_type': 'work'})
```

## Performance Optimization

### Reduce APK Size
```ini
# In buildozer.spec
[app]
android.private_storage = True
android.arch = arm64-v8a  # Target specific architecture
requirements = python3,kivy==2.1.0,pyjnius  # Minimal requirements
```

### Optimize UI Performance
```python
# In main.py, reduce UI updates
def update_display(self):
    # Only update if display values actually changed
    new_time_text = f'{minutes:02d}:{seconds:02d}'
    if self.timer_label.text != new_time_text:
        self.timer_label.text = new_time_text
```

### Memory Management
```python
# Add to app lifecycle
def on_pause(self):
    # Save state and reduce memory usage
    self.save_settings()
    return True

def on_resume(self):
    # Restore full functionality
    self.timer_screen.update_display()
```

## Troubleshooting Common Issues

### Build Issues

**"Command failed: buildozer android debug"**
```bash
# Clean everything and rebuild
rm -rf .buildozer
buildozer android clean
buildozer android debug
```

**Java version conflicts:**
```bash
# Check Java version
java -version

# Install Java 8 if needed (Ubuntu)
sudo apt install openjdk-8-jdk
sudo update-alternatives --config java
export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
```

**Android SDK issues:**
```bash
# Let buildozer download fresh SDK
rm -rf ~/.buildozer/android/platform/android-sdk
buildozer android debug
```

### Runtime Issues

**Timer doesn't work in background (Android):**
- Check device battery optimization settings
- Verify WAKE_LOCK permission in buildozer.spec
- Test on multiple devices (behavior varies by manufacturer)

**No notifications:**
- Check device notification settings
- Verify plyer is in requirements.txt
- Test with different notification methods

**App crashes on startup:**
```bash
# Check device logs
buildozer android logcat | grep python
```

**Settings not persisting:**
- Check app permissions for file access
- Verify user_data_dir is accessible
- Check for JSON serialization errors

### Store Rejection Issues

**Google Play:**
- Ensure target API level is current (API 33+)
- Add privacy policy if collecting any data
- Test on multiple devices and screen sizes

**App Store:**
- Ensure app works on all supported iOS versions
- Add proper metadata and descriptions
- Test thoroughly on real devices

## Marketing and Launch

### Pre-Launch
1. **Beta Testing:**
   - Use Google Play Internal Testing
   - TestFlight for iOS
   - Get feedback from 10-20 users

2. **App Store Optimization:**
   - Research keywords: "pomodoro", "focus", "productivity", "timer"
   - Create compelling screenshots
   - Write clear, benefit-focused description

### Launch Strategy
1. **Soft Launch:** Release in 1-2 countries first
2. **Monitor:** Check crash reports and user feedback
3. **Iterate:** Fix critical issues quickly
4. **Full Launch:** Roll out globally

### Post-Launch
1. **Monitor Reviews:** Respond to user feedback
2. **Update Regularly:** Bug fixes and feature updates
3. **Analyze Usage:** Use built-in analytics to understand user behavior
4. **Marketing:** Share on productivity communities and social media

## Monetization Options (Future)

If you want to monetize later:

1. **Premium Features:**
   - Custom themes
   - Advanced statistics
   - Cloud sync
   - Team/group timers

2. **Subscription Model:**
   - Premium timer sounds
   - Detailed productivity reports
   - Integration with calendar apps

3. **One-time Purchase:**
   - Pro version with all features
   - No ads (if you add ads to free version)

Remember to comply with app store guidelines for any monetization strategy.

---

**Good luck with your Pomodoro Timer app! 🍅⏰**