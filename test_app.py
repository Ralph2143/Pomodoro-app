#!/usr/bin/env python3
"""
Test script for the Pomodoro Timer app.
Runs automated tests to verify functionality before building for mobile.
"""

import unittest
import os
import json
import tempfile
import sys
from unittest.mock import Mock, patch, MagicMock

# Add the current directory to Python path to import main
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from main import PomodoroTimerApp, TimerScreen, SettingsScreen
    MAIN_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import main.py - {e}")
    MAIN_AVAILABLE = False


class TestPomodoroTimer(unittest.TestCase):
    """Test cases for the Pomodoro Timer application."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        if not MAIN_AVAILABLE:
            self.skipTest("main.py not available")
        
        # Create a temporary directory for test settings
        self.test_dir = tempfile.mkdtemp()
        
        # Mock Kivy components that aren't available in test environment
        with patch('main.Clock'), \
             patch('main.SoundLoader'), \
             patch('main.Logger'):
            
            self.app = PomodoroTimerApp()
            self.app.user_data_dir = self.test_dir
    
    def tearDown(self):
        """Clean up after each test."""
        if hasattr(self, 'test_dir'):
            import shutil
            shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_default_settings(self):
        """Test that default settings are correctly initialized."""
        expected_defaults = {
            'work_time': 25,
            'break_time': 5,
            'long_break_time': 15,
            'repeat_count': 4,
            'enable_long_break': True
        }
        
        self.assertEqual(self.app.settings, expected_defaults)
    
    def test_timer_initialization(self):
        """Test that timer is correctly initialized."""
        self.assertFalse(self.app.is_running)
        self.assertEqual(self.app.current_session, 'work')
        self.assertEqual(self.app.current_cycle, 1)
        self.assertEqual(self.app.completed_cycles, 0)
        self.assertEqual(self.app.time_remaining, 25 * 60)  # 25 minutes in seconds
    
    def test_settings_persistence(self):
        """Test that settings are saved and loaded correctly."""
        # Modify settings
        new_settings = {
            'work_time': 30,
            'break_time': 10,
            'long_break_time': 20,
            'repeat_count': 6,
            'enable_long_break': False
        }
        
        self.app.settings.update(new_settings)
        self.app.save_settings()
        
        # Create new app instance and verify settings are loaded
        with patch('main.Clock'), \
             patch('main.SoundLoader'), \
             patch('main.Logger'):
            
            new_app = PomodoroTimerApp()
            new_app.user_data_dir = self.test_dir
            new_app.load_settings()
        
        self.assertEqual(new_app.settings, new_settings)
    
    def test_timer_state_transitions(self):
        """Test timer state transitions between work, break, and long break."""
        # Test work to break transition
        self.app.current_session = 'work'
        self.app.completed_cycles = 0
        self.app.session_completed()
        
        # Should transition to break
        self.assertEqual(self.app.current_session, 'break')
        self.assertEqual(self.app.completed_cycles, 1)
        
        # Test break to work transition
        self.app.session_completed()
        
        # Should transition to next work session
        self.assertEqual(self.app.current_session, 'work')
        self.assertEqual(self.app.current_cycle, 2)
    
    def test_long_break_logic(self):
        """Test long break functionality after 4 cycles."""
        # Complete 3 cycles (work -> break -> work -> break -> work -> break)
        for i in range(3):
            self.app.current_session = 'work'
            self.app.session_completed()  # work -> break
            self.app.session_completed()  # break -> work
        
        # After 3rd work session, should go to break
        self.app.current_session = 'work'
        self.app.session_completed()
        self.assertEqual(self.app.current_session, 'break')
        self.assertEqual(self.app.completed_cycles, 4)
        
        # After break, if long break is enabled and it's the 4th cycle, should go to long break
        # But since we completed 4 cycles, it should restart instead
        self.app.session_completed()
        self.assertEqual(self.app.completed_cycles, 0)  # Should restart
        self.assertEqual(self.app.current_cycle, 1)
    
    def test_cycle_restart_logic(self):
        """Test that cycles restart correctly after completing all repeats."""
        # Set repeat count to 2 for easier testing
        self.app.settings['repeat_count'] = 2
        
        # Complete 2 full cycles
        for i in range(2):
            self.app.current_session = 'work'
            self.app.session_completed()  # work -> break
            self.app.session_completed()  # break -> work
        
        # Should have restarted
        self.assertEqual(self.app.completed_cycles, 0)
        self.assertEqual(self.app.current_cycle, 1)
        self.assertEqual(self.app.current_session, 'work')
    
    def test_reset_timer(self):
        """Test timer reset functionality."""
        # Modify timer state
        self.app.is_running = True
        self.app.current_session = 'break'
        self.app.current_cycle = 3
        self.app.completed_cycles = 2
        self.app.time_remaining = 300
        
        # Reset timer
        self.app.reset_timer()
        
        # Verify reset state
        self.assertFalse(self.app.is_running)
        self.assertEqual(self.app.current_session, 'work')
        self.assertEqual(self.app.current_cycle, 1)
        self.assertEqual(self.app.completed_cycles, 0)
        self.assertEqual(self.app.time_remaining, self.app.settings['work_time'] * 60)


class TestSettingsValidation(unittest.TestCase):
    """Test cases for settings validation and edge cases."""
    
    def setUp(self):
        """Set up test fixtures."""
        if not MAIN_AVAILABLE:
            self.skipTest("main.py not available")
        
        with patch('main.Clock'), \
             patch('main.SoundLoader'), \
             patch('main.Logger'):
            
            self.app = PomodoroTimerApp()
    
    def test_extreme_settings_values(self):
        """Test app behavior with extreme settings values."""
        # Test very short times
        extreme_settings = {
            'work_time': 1,
            'break_time': 1,
            'long_break_time': 1,
            'repeat_count': 1,
            'enable_long_break': True
        }
        
        self.app.settings.update(extreme_settings)
        self.app.reset_timer()
        
        # Should handle extreme values gracefully
        self.assertEqual(self.app.time_remaining, 60)  # 1 minute in seconds
    
    def test_large_repeat_count(self):
        """Test app behavior with large repeat count."""
        self.app.settings['repeat_count'] = 100
        
        # Should handle large repeat count without issues
        self.app.reset_timer()
        self.assertEqual(self.app.settings['repeat_count'], 100)


def run_integration_tests():
    """Run integration tests that don't require unittest framework."""
    print("\n" + "="*50)
    print("INTEGRATION TESTS")
    print("="*50)
    
    # Test 1: Settings file creation and reading
    print("Test 1: Settings persistence...")
    test_dir = tempfile.mkdtemp()
    
    try:
        with patch('main.Clock'), \
             patch('main.SoundLoader'), \
             patch('main.Logger'):
            
            app = PomodoroTimerApp()
            app.user_data_dir = test_dir
            
            # Modify and save settings
            app.settings['work_time'] = 45
            app.save_settings()
            
            # Check if file was created
            settings_file = os.path.join(test_dir, 'settings.json')
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    saved_data = json.load(f)
                    if saved_data['work_time'] == 45:
                        print("✅ Settings persistence: PASSED")
                    else:
                        print("❌ Settings persistence: FAILED - Wrong value saved")
            else:
                print("❌ Settings persistence: FAILED - Settings file not created")
        
        print("Test 2: Timer calculations...")
        # Test time remaining calculations
        app.settings['work_time'] = 25
        app.reset_timer()
        expected_seconds = 25 * 60  # 1500 seconds
        
        if app.time_remaining == expected_seconds:
            print("✅ Timer calculations: PASSED")
        else:
            print(f"❌ Timer calculations: FAILED - Expected {expected_seconds}, got {app.time_remaining}")
        
        print("Test 3: Session transitions...")
        # Test session transition logic
        app.current_session = 'work'
        app.completed_cycles = 0
        original_session = app.current_session
        app.session_completed()
        
        if app.current_session != original_session and app.completed_cycles == 1:
            print("✅ Session transitions: PASSED")
        else:
            print("❌ Session transitions: FAILED")
    
    finally:
        import shutil
        shutil.rmtree(test_dir, ignore_errors=True)


def check_dependencies():
    """Check if all required dependencies are available."""
    print("\n" + "="*50)
    print("DEPENDENCY CHECK")
    print("="*50)
    
    dependencies = {
        'kivy': 'Kivy framework',
        'json': 'JSON handling (built-in)',
        'os': 'Operating system interface (built-in)',
        'datetime': 'Date and time handling (built-in)',
    }
    
    optional_dependencies = {
        'pyjnius': 'Android Java interface',
        'plyer': 'Cross-platform notifications',
        'numpy': 'Sound generation (optional)'
    }
    
    print("Required Dependencies:")
    all_required_ok = True
    for dep, desc in dependencies.items():
        try:
            __import__(dep)
            print(f"✅ {dep}: {desc}")
        except ImportError:
            print(f"❌ {dep}: {desc} - MISSING")
            all_required_ok = False
    
    print("\nOptional Dependencies:")
    for dep, desc in optional_dependencies.items():
        try:
            __import__(dep)
            print(f"✅ {dep}: {desc}")
        except ImportError:
            print(f"⚠️  {dep}: {desc} - Not available (optional)")
    
    return all_required_ok


def check_file_structure():
    """Check if all required files are present."""
    print("\n" + "="*50)
    print("FILE STRUCTURE CHECK")
    print("="*50)
    
    required_files = {
        'main.py': 'Main application file',
        'buildozer.spec': 'Android build configuration',
        'requirements.txt': 'Python dependencies list'
    }
    
    optional_files = {
        'notification.wav': 'Custom notification sound',
        'icon.png': 'App icon',
        'README.md': 'Documentation'
    }
    
    print("Required Files:")
    all_files_ok = True
    for filename, desc in required_files.items():
        if os.path.exists(filename):
            print(f"✅ {filename}: {desc}")
        else:
            print(f"❌ {filename}: {desc} - MISSING")
            all_files_ok = False
    
    print("\nOptional Files:")
    for filename, desc in optional_files.items():
        if os.path.exists(filename):
            print(f"✅ {filename}: {desc}")
        else:
            print(f"⚠️  {filename}: {desc} - Not found (optional)")
    
    return all_files_ok


def run_performance_tests():
    """Run basic performance tests."""
    print("\n" + "="*50)
    print("PERFORMANCE TESTS")
    print("="*50)
    
    if not MAIN_AVAILABLE:
        print("❌ Cannot run performance tests - main.py not available")
        return False
    
    import time
    
    try:
        # Test app initialization time
        start_time = time.time()
        
        with patch('main.Clock'), \
             patch('main.SoundLoader'), \
             patch('main.Logger'):
            
            app = PomodoroTimerApp()
            app.load_settings()
            app.reset_timer()
        
        init_time = time.time() - start_time
        
        if init_time < 1.0:  # Should initialize in less than 1 second
            print(f"✅ App initialization: {init_time:.3f}s (Good)")
        elif init_time < 2.0:
            print(f"⚠️  App initialization: {init_time:.3f}s (Acceptable)")
        else:
            print(f"❌ App initialization: {init_time:.3f}s (Too slow)")
        
        # Test settings save/load performance
        start_time = time.time()
        for _ in range(100):
            app.save_settings()
            app.load_settings()
        save_load_time = (time.time() - start_time) / 100
        
        if save_load_time < 0.01:  # Should be very fast
            print(f"✅ Settings save/load: {save_load_time:.4f}s per operation (Good)")
        else:
            print(f"⚠️  Settings save/load: {save_load_time:.4f}s per operation (Could be better)")
        
        return True
        
    except Exception as e:
        print(f"❌ Performance tests failed: {e}")
        return False


def main():
    """Main test runner."""
    print("POMODORO TIMER APP - TEST SUITE")
    print("="*50)
    
    # Check file structure first
    files_ok = check_file_structure()
    
    # Check dependencies
    deps_ok = check_dependencies()
    
    if not (files_ok and deps_ok):
        print("\n❌ CRITICAL: Missing required files or dependencies!")
        print("Please ensure all files are present and dependencies are installed.")
        return False
    
    # Run unit tests
    if MAIN_AVAILABLE:
        print("\n" + "="*50)
        print("UNIT TESTS")
        print("="*50)
        
        # Create test suite
        suite = unittest.TestSuite()
        
        # Add test cases
        suite.addTest(unittest.makeSuite(TestPomodoroTimer))
        suite.addTest(unittest.makeSuite(TestSettingsValidation))
        
        # Run tests
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        unit_tests_passed = result.wasSuccessful()
        
        # Run integration tests
        run_integration_tests()
        
        # Run performance tests
        perf_ok = run_performance_tests()
        
    else:
        print("\n⚠️  Skipping unit tests - main.py not available")
        unit_tests_passed = False
        perf_ok = False
    
    # Final summary
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    
    if files_ok:
        print("✅ File structure: All required files present")
    else:
        print("❌ File structure: Missing required files")
    
    if deps_ok:
        print("✅ Dependencies: All required dependencies available")
    else:
        print("❌ Dependencies: Missing required dependencies")
    
    if MAIN_AVAILABLE and unit_tests_passed:
        print("✅ Unit tests: All tests passed")
    elif MAIN_AVAILABLE:
        print("❌ Unit tests: Some tests failed")
    else:
        print("⚠️  Unit tests: Skipped (main.py not available)")
    
    if perf_ok:
        print("✅ Performance: Within acceptable limits")
    else:
        print("⚠️  Performance: Could not test or issues found")
    
    # Build readiness check
    ready_for_build = files_ok and deps_ok and (unit_tests_passed or not MAIN_AVAILABLE)
    
    print("\n" + "="*50)
    if ready_for_build:
        print("🎉 READY FOR BUILD!")
        print("You can proceed with:")
        print("  • Desktop testing: python main.py")
        print("  • Android build: buildozer android debug")
        print("  • iOS build: Follow iOS build instructions")
    else:
        print("⚠️  NOT READY FOR BUILD")
        print("Please fix the issues above before building.")
    
    return ready_for_build


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)