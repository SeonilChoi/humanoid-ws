# Prints the build flag that puts the short git hash into the firmware.
import subprocess

try:
    rev = subprocess.check_output(["git", "rev-parse", "--short=8", "HEAD"], text=True).strip()
    if subprocess.call(["git", "diff", "--quiet", "HEAD", "--", "."]) != 0:
        rev = rev[:7] + "+"
except Exception:
    rev = "unknown"
print('-DFW_GIT_HASH=\\"%s\\"' % rev[:8])
