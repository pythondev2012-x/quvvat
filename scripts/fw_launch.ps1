Start-Process powershell -Verb RunAs -ArgumentList @(
  '-NoProfile',
  '-ExecutionPolicy', 'Bypass',
  '-File', 'C:\Users\Thebe\fw_allow_8000.ps1'
)
