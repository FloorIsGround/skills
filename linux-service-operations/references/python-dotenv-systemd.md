# Python dotenv in systemd services

## The pitfall

`python-dotenv`'s `load_dotenv()` without an explicit path relies on `os.getcwd()` at call time. In a systemd service, the CWD is set by `WorkingDirectory=` in the unit file, but this may not be established before the Python module is imported. The result:

- `load_dotenv()` finds and reads the `.env` file (returns `True`)
- But the env vars never appear in the running process
- The service starts cleanly with no errors
- Application code falls back to hardcoded defaults (`"changeme"`, etc.)
- All endpoints appear to work, but authentication/usem is silently broken

## Diagnosis pattern

1. **Check the process environment directly:**
   ```bash
   PID=$(pgrep -f "uvicorn main:app" | head -1)
   strings /proc/$PID/environ | grep KEY_NAME
   ```
   Empty output = the env var was never loaded.

2. **Verify the `.env` file exists and has correct content:**
   ```bash
   file /path/to/service/.env          # should be ASCII text
   grep '^KEY_NAME=' /path/to/service/.env  # should show the key
   ```

3. **Test `load_dotenv()` manually from the service directory:**
   ```bash
   cd /path/to/service
   python3 -c "from dotenv import load_dotenv; import os; load_dotenv(); print('KEY:', os.environ.get('KEY_NAME', 'NOT SET'))"
   ```
   If this works but the service doesn't, the issue is CWD at import time.

4. **Check systemd working directory:**
   ```bash
   ls -la /proc/$PID/cwd  # should point to the service directory
   cat /etc/systemd/system/service-name.service | grep WorkingDirectory
   ```

## The fix

Always pass an explicit path to `load_dotenv()`:

```python
from pathlib import Path
from dotenv import load_dotenv

# WRONG - relies on CWD at import time
load_dotenv()

# RIGHT - uses the script's own directory
load_dotenv(Path(__file__).parent / ".env")
```

## Verification after fix

```bash
sudo systemctl restart service-name
sleep 2
PID=$(pgrep -f "uvicorn main:app" | head -1)
strings /proc/$PID/environ | grep KEY_NAME
# Should now show the key value
```

## Related: multiple API keys for different endpoints

Some services define separate keys for different endpoint classes (e.g., `BB_API_KEY` for uploads, `BB_STATUS_KEY` for admin/status). When debugging auth failures:

- Check which endpoint class the failing route uses
- Verify the correct key is being sent
- The `.env` may have both keys set to different values
- A key that works for one endpoint class may not work for another
