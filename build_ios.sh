#!/bin/bash

# iOS Build Script for Pomodoro Timer
# This script automates the iOS build process using kivy-ios

set -e  # Exit on any error

echo "🍎 Pomodoro Timer - iOS Build Script"
echo "====================================="

# Check if we're on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "❌ Error: iOS builds require macOS"
    exit 1
fi

# Check if Xcode is installed
if ! command -v xcodebuild &> /dev/null; then
    echo "❌ Error: Xcode is not installed"
    echo "Please install Xcode from the App Store"
    exit 1
fi

# Configuration
APP_NAME="PomodoroTimer"
BUNDLE_ID="com.yourcompany.pomodoro-timer"
PROJECT_DIR=$(pwd)
BUILD_DIR="ios_build"

echo "📋 Build Configuration:"
echo "   App Name: $APP_NAME"
echo "   Bundle ID: $BUNDLE_ID"
echo "   Project Directory: $PROJECT_DIR"
echo "   Build Directory: $BUILD_DIR"
echo ""

# Create virtual environment if it doesn't exist
if [ ! -d "ios_env" ]; then
    echo "🔧 Creating Python virtual environment..."
    python3 -m venv ios_env
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source ios_env/bin/activate

# Install/upgrade kivy-ios
echo "📦 Installing kivy-ios..."
pip install --upgrade kivy-ios

# Clean any previous builds
if [ -d "$BUILD_DIR" ]; then
    echo "🧹 Cleaning previous build..."
    rm -rf "$BUILD_DIR"
fi

# Create build directory
mkdir -p "$BUILD_DIR"

echo "🔨 Building iOS dependencies..."
echo "This may take 15-30 minutes for the first build..."

# Build Python and Kivy for iOS
toolchain build python3 kivy

# Create the iOS project
echo "📱 Creating iOS project..."
cd "$BUILD_DIR"

# Create the iOS project with our app
toolchain create "$APP_NAME" "$PROJECT_DIR"

echo "✅ iOS project created successfully!"
echo ""
echo "📂 Project Location: $BUILD_DIR/$APP_NAME-ios"
echo ""
echo "🎯 Next Steps:"
echo "1. Open $BUILD_DIR/$APP_NAME-ios/$APP_NAME.xcodeproj in Xcode"
echo "2. Configure signing and team:"
echo "   - Select your project in the navigator"
echo "   - Go to 'Signing & Capabilities'"
echo "   - Select your development team"
echo "   - Change bundle identifier if needed: $BUNDLE_ID"
echo "3. Add required capabilities (if needed):"
echo "   - Background Processing (for background timer)"
echo "   - Push Notifications (if using notifications)"
echo "4. Build and run on device or simulator"
echo ""
echo "💡 Tips:"
echo "   - Use a real device for testing timer functionality"
echo "   - Test background execution thoroughly"
echo "   - Configure app icon and launch screen in Xcode"
echo ""

# Optional: Open Xcode project automatically
read -p "🚀 Open Xcode project now? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    open "$APP_NAME-ios/$APP_NAME.xcodeproj"
fi

echo "✨ iOS build setup complete!"