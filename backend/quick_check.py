import os
import sys

print("=" * 60)
print("Quick Model File Check")
print("=" * 60)

# Get current directory
current_dir = os.getcwd()
print(f"\nCurrent directory: {current_dir}")

# Check for model file
model_file = "best_brain_tumor_model.pth"
model_exists = os.path.exists(model_file)

print(f"\nLooking for: {model_file}")
print(f"File exists: {'✅ YES' if model_exists else '❌ NO'}")

if model_exists:
    size = os.path.getsize(model_file)
    size_mb = size / (1024 * 1024)
    print(f"File size: {size_mb:.2f} MB")
    
    if size_mb < 10:
        print("⚠️  WARNING: File is very small, might be corrupted!")
    elif size_mb > 500:
        print("⚠️  WARNING: File is very large, might be wrong file!")
    else:
        print("✅ File size looks reasonable")
else:
    print("\n" + "=" * 60)
    print("❌ MODEL FILE NOT FOUND!")
    print("=" * 60)
    print("\nSearching for .pth files in current directory...")
    pth_files = [f for f in os.listdir('.') if f.endswith('.pth') or f.endswith('.pt')]
    
    if pth_files:
        print("\nFound these model files:")
        for f in pth_files:
            size = os.path.getsize(f)
            print(f"  - {f} ({size / (1024*1024):.2f} MB)")
        print(f"\nRename one of these to '{model_file}' or update the path in simple_api.py")
    else:
        print("\n❌ No .pth or .pt files found in current directory!")
        print("\nYou need to:")
        print("  1. Train the model (creates best_brain_tumor_model.pth)")
        print("  2. OR copy the model file to this directory")
        print("  3. OR download it from wherever you stored it")

print("\n" + "=" * 60)

# Check if simple_api.py exists
if os.path.exists("simple_api.py"):
    print("✅ simple_api.py found in current directory")
else:
    print("⚠️  simple_api.py not found - are you in the right directory?")

print("=" * 60)

# Try to import torch
print("\nChecking Python packages...")
try:
    import torch
    print(f"✅ PyTorch installed (version {torch.__version__})")
except ImportError:
    print("❌ PyTorch not installed! Run: pip install torch torchvision")

try:
    import torchvision
    print(f"✅ torchvision installed")
except ImportError:
    print("❌ torchvision not installed! Run: pip install torchvision")

print("=" * 60)

if not model_exists:
    print("\n⚠️  NEXT STEPS:")
    print("1. Find or train your model file")
    print("2. Place 'best_brain_tumor_model.pth' in this directory:")
    print(f"   {current_dir}")
    print("3. Restart simple_api.py")
    sys.exit(1)
else:
    print("\n✅ Model file found! If you still get errors:")
    print("1. Make sure you restarted simple_api.py")
    print("2. Check the server startup logs")
    print("3. Look for 'Model loaded successfully' message")