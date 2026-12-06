import os, subprocess, shutil, sys, tty, termios
from imgcat import imgcat

def get_arrow_key():
    """Get a single keystroke without requiring Enter"""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
        # Handle arrow keys (they send escape sequences)
        if ch == '\x1b':  # ESC character
            ch += sys.stdin.read(2)  # Read the next 2 chars for arrow keys
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

# Ensure output directories exist
os.makedirs('keepers', exist_ok=True)
os.makedirs('tossers', exist_ok=True)

for directory, subs, files in os.walk('screenshots'):
    for file in files:
        path = f'screenshots/{file}'
        print(path)
        # subprocess.run(f"imgcat {path}", shell=True)
        imgcat(open(path))
        print("Press LEFT arrow to delete, RIGHT arrow to keep...")
        key = get_arrow_key()

        if key == '\x1b[C':  # Right arrow
            print("\nKeeping image")
            shutil.move(path, f"keepers/{file}")
        elif key == '\x1b[D':  # Left arrow
            print("\nDeleting image")
            shutil.move(path, f"tossers/{file}")
        else:
            print(f"\nUnknown key, skipping... (press LEFT or RIGHT arrow)")
            continue
    print ("deleting " + directory)
    try:
        os.rmdir(directory)  # this will only remove if empty
    except:
        pass