$ErrorActionPreference = "Continue"
Write-Output "=== PYTHONW ==="
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | ForEach-Object {
  Write-Output ("PID={0}; EXE={1}; CMD={2}" -f $_.ProcessId,$_.ExecutablePath,$_.CommandLine)
}
Write-Output "=== JARVIS LOG TAIL ==="
Get-Content "C:\JARVIS\logs\jarvis.log" -Tail 60 -ErrorAction SilentlyContinue
