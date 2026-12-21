for p in $(powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"name='editor.exe'\" | Where-Object { \$_.CommandLine -like '*--pipe breach*' }).ProcessId"); do taskkill //PID $p //F > /dev/null; done
sleep 1
