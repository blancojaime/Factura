@echo off
rem Une las partes y deja EvaluadorANPE-Setup-1.0.0.exe en esta carpeta
copy /b EvaluadorANPE-Setup-1.0.0.exe.*.part EvaluadorANPE-Setup-1.0.0.exe
certutil -hashfile EvaluadorANPE-Setup-1.0.0.exe SHA256
echo Debe ser: 515e5107792d5cd112d23ea2e4434de295dbaee69207e6dc8fd7bc24ddda7ea7
pause
