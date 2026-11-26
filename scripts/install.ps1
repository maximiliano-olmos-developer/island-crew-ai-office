# ISLAND CREW AI OFFICE - instalacion en Windows 10/11 (sin administrador). Coste de software: 0 EUR.
# Alcance: oficina + agentes + voz. La centralita telefonica (Asterisk) NO esta incluida en Windows.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
function Step($t) { Write-Host "`n>> $t" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "  OK  $t" -ForegroundColor Green }
function Warn($t) { Write-Host "  !   $t" -ForegroundColor Yellow }
$Model = if ($env:ICO_DEFAULT_MODEL) { $env:ICO_DEFAULT_MODEL } else { "qwen2.5:3b" }

# ---------- 1. Python ----------
Step "1/6 Python 3.10-3.12"
function Find-Python {
    $cands = @(
        @("py", "-3.12"), @("py", "-3.11"), @("py", "-3.10"), @("python"),
        @("$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"),
        @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe")
    )
    foreach ($c in $cands) {
        try {
            $exe = $c[0]; $rest = @(); if ($c.Length -gt 1) { $rest = $c[1..($c.Length - 1)] }
            $v = & $exe @rest --version 2>&1 | Out-String
            if ($v -match "Python 3\.(10|11|12)\.") {
                $path = (& $exe @rest -c "import sys; print(sys.executable)").Trim()
                if ($path -and (Test-Path $path)) { return $path }
            }
        } catch { }
    }
    return $null
}
$Py = Find-Python
if (-not $Py) {
    Write-Host "  Descargando Python 3.11 (instalacion solo para tu usuario)..."
    $inst = Join-Path $env:TEMP "python-3.11.9-amd64.exe"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe" -OutFile $inst
    Start-Process -FilePath $inst -ArgumentList "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_test=0" -Wait
    $Py = Find-Python
}
if (-not $Py) { throw "No se pudo instalar Python 3.10-3.12. Instalalo desde python.org y vuelve a ejecutar." }
Ok "Python: $Py"

# ---------- 2. Entorno ----------
Step "2/6 Entorno y dependencias (solo dentro de esta carpeta)"
if (-not (Test-Path ".venv\Scripts\python.exe")) { & $Py -m venv .venv }
$VPy = Join-Path $Root ".venv\Scripts\python.exe"
& $VPy -m pip install -q --upgrade pip
& $VPy -m pip install -q -r requirements.txt
& $VPy -m pip install -q pillow
Ok "Dependencias instaladas"

# ---------- 3. Configuracion ----------
Step "3/6 Configuracion"
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
New-Item -ItemType Directory -Force -Path "data\logs" | Out-Null
Ok "Configuracion lista (.env)"

# ---------- 4. IA local (Ollama) ----------
Step "4/6 IA local (Ollama, gratuito)"
function Find-Ollama {
    $c = Get-Command ollama -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($p in @("$env:LOCALAPPDATA\Programs\Ollama\ollama.exe", "C:\Program Files\Ollama\ollama.exe")) { if (Test-Path $p) { return $p } }
    return $null
}
$Oll = Find-Ollama
if (-not $Oll) {
    Write-Host "  Descargando Ollama (unos 200 MB)..."
    $oi = Join-Path $env:TEMP "OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $oi
    Start-Process -FilePath $oi -ArgumentList "/SILENT" -Wait
    $Oll = Find-Ollama
}
if (-not $Oll) { Warn "Ollama no se pudo instalar. Instalalo desde ollama.com; la oficina avisara en Modelos IA." }
else {
    Ok "Ollama: $Oll"
    $up = $false
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null; $up = $true } catch { }
    if (-not $up) {
        Start-Process -FilePath $Oll -ArgumentList "serve" -WindowStyle Hidden
        for ($i = 0; $i -lt 30; $i++) {
            Start-Sleep -Milliseconds 500
            try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 1 | Out-Null; $up = $true; break } catch { }
        }
    }
    $have = (& $Oll list 2>$null | Out-String)
    if ($have -match [regex]::Escape($Model)) { Ok "Modelo $Model ya instalado" }
    else { Write-Host "  Descargando el modelo $Model (unos 2 GB)..."; & $Oll pull $Model; Ok "Modelo $Model listo" }
}

# ---------- 5. Voz ----------
Step "5/6 Voz (reconocimiento y voces)"
try {
    & $VPy -m pip install -q -r requirements-voice.txt
    & $VPy -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8'); print('  OK  Reconocimiento de voz listo')"
    $kd = Join-Path $Root "data\voces\kokoro"
    New-Item -ItemType Directory -Force -Path $kd | Out-Null
    $u = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
    foreach ($f in @("kokoro-v1.0.onnx", "voices-v1.0.bin")) {
        $dst = Join-Path $kd $f
        if (-not (Test-Path $dst) -or (Get-Item $dst).Length -lt 1000) { Invoke-WebRequest -Uri "$u/$f" -OutFile $dst }
    }
    Ok "Voces neuronales descargadas"
} catch { Warn "La voz local no se instalo del todo ($($_.Exception.Message)). Se usaran las voces de Windows." }

# ---------- 6. Base de datos y accesos directos ----------
Step "6/6 Comprobacion y accesos directos"
& $VPy -c "import sys; sys.path.insert(0,'backend'); from app import db, agents; db.connect(); agents.seed(); print('  OK  Base de datos y organigrama:', db.scalar('select count(*) from agents'), 'agentes')"
$ico = Join-Path $Root "desktop\icon.ico"
try { & $VPy -c "from PIL import Image; Image.open(r'desktop\icon.png').save(r'desktop\icon.ico', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])" } catch { }
$ws = New-Object -ComObject WScript.Shell
$targets = @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"))
foreach ($dir in $targets) {
    $lnk = $ws.CreateShortcut((Join-Path $dir "Island Crew IA CALL CENTER SOFTWARE AND HARDWARE.lnk"))
    $lnk.TargetPath = Join-Path $Root ".venv\Scripts\pythonw.exe"
    $lnk.Arguments = '"' + (Join-Path $Root "desktop\launcher.py") + '"'
    $lnk.WorkingDirectory = $Root
    if (Test-Path $ico) { $lnk.IconLocation = $ico }
    $lnk.Save()
}
Ok "Accesos directos creados (Escritorio y menu Inicio)"
Write-Host "`nListo. Abre 'Island Crew IA CALL CENTER SOFTWARE AND HARDWARE' desde el Escritorio." -ForegroundColor Green
Write-Host "Nota: en Windows no esta incluida la centralita telefonica (Asterisk)."
