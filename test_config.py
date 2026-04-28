"""
Quick test script to verify environment and configuration
"""
import sys
import os

print("=" * 60)
print("ROOTS CHATBOT - CONFIGURATION TEST")
print("=" * 60)

# Check required files
required_files = [
    ".env.example",
    "config.py",
    "schemas.py",
    "logger_config.py",
    "exceptions.py",
    "events.py",
    "main.py",
    "requirements.txt",
]

print("\n✓ Checking required files...")
for file in required_files:
    if os.path.exists(file):
        print(f"  ✅ {file}")
    else:
        print(f"  ❌ {file} - MISSING")

# Check imports
print("\n✓ Checking imports...")
try:
    from config import get_settings
    print("  ✅ config.py - Settings loaded successfully")
except Exception as e:
    print(f"  ❌ config.py - Error: {e}")

try:
    from schemas import ChatRequest, ChatResponse
    print("  ✅ schemas.py - Request/Response schemas loaded")
except Exception as e:
    print(f"  ❌ schemas.py - Error: {e}")

try:
    from logger_config import setup_logging, get_logger
    print("  ✅ logger_config.py - Logging configured")
except Exception as e:
    print(f"  ❌ logger_config.py - Error: {e}")

try:
    from exceptions import ChatbotException
    print("  ✅ exceptions.py - Custom exceptions loaded")
except Exception as e:
    print(f"  ❌ exceptions.py - Error: {e}")

# Test settings validation
print("\n✓ Testing settings validation...")
try:
    settings = get_settings()
    print(f"  ✅ Settings validated:")
    print(f"     - Host: {settings.HOST}:{settings.PORT}")
    print(f"     - Debug: {settings.DEBUG}")
    print(f"     - Max message length: {settings.MAX_MESSAGE_LENGTH}")
    print(f"     - Max sessions: {settings.MAX_SESSIONS}")
    print(f"     - Log level: {settings.LOG_LEVEL}")
except Exception as e:
    print(f"  ❌ Settings validation failed: {e}")

# Check data file
print("\n✓ Checking data files...")
if os.path.exists("data/final_smart_chatbot_dataset.csv"):
    print("  ✅ Dataset found")
else:
    print("  ⚠️  Dataset not found (dataset removal confirmed; this is expected)")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
