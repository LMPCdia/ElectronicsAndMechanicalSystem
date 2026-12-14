# Instalador de equipo-ingenieria en Windows.
# Uso (PowerShell, NO hace falta administrador):
#   powershell -ExecutionPolicy Bypass -File .\instalar.ps1
# Que hace (cada paso se salta si ya esta hecho):
#   1. uv (para el servidor MCP de Fusion y el entorno de CadQuery)
#   2. Java 17 o mas nuevo (Freerouting no corre con Java 8): si falta, baja Java 21 portable (Temurin); variable JAVA
#   3. Freerouting 1.9.0 en %LOCALAPPDATA%\equipo-ingenieria\ y variable FREEROUTING_JAR
#   4. Entorno de Python con CadQuery para el generador de cajas; variable CAJA_PYTHON
#   5. Busca un KiCad cuyo Python tenga el modulo pcbnew; variables KICAD_PYTHON, KICAD_FOOTPRINT_DIR, KICAD_SYMBOL_DIR
#   6. Registra el MCP de Fusion en la app de escritorio de Claude (instalacion normal y de Microsoft Store), con copia de seguridad
#   7. Si esta Claude Code (comando "claude"): agrega el marketplace, instala el plugin y registra el MCP
#   8. Copia los complementos de Fusion si no estan
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # en PowerShell 5 la barra de progreso hace las descargas muchisimo mas lentas
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$Tools = Join-Path $env:LOCALAPPDATA "equipo-ingenieria"
$McpFrom = "git+https://github.com/faust-machines/fusion360-mcp-server@19b9f1e"
New-Item -ItemType Directory -Force -Path $Tools | Out-Null
function Paso($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Ok($t) { Write-Host "   OK  $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "   !!  $t" -ForegroundColor Yellow }
function Salida($exe) {
    # ejecuta un programa y devuelve stdout+stderr como texto; en PowerShell 5 con "Stop", lo que va a stderr
    # (p. ej. java -version) se volveria una excepcion, por eso se baja a "Continue" solo aca
    $ErrorActionPreference = "Continue"
    $o = (& $exe @args 2>&1 | ForEach-Object { "$_" }) -join "`n"
    $script:Codigo = $LASTEXITCODE
    return $o
}
function Refrescar-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") }

Paso "1/8 uv"
if (Get-Command uvx -ErrorAction SilentlyContinue) { Ok "uv ya instalado" }
else {
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    Refrescar-Path
    if (Get-Command uvx -ErrorAction SilentlyContinue) { Ok "uv instalado" } else { Aviso "uv no quedo en el PATH: cerra y abri PowerShell y volve a correr el script" }
}
$Uvx = (Get-Command uvx -ErrorAction SilentlyContinue).Source

Paso "2/8 Java 17+"
function Version-Java($exe) {
    try { $o = Salida $exe -version } catch { return 0 }
    if ($o -match 'version "1\.(\d+)') { return [int]$Matches[1] }      # 1.8 -> 8
    if ($o -match 'version "(\d+)') { return [int]$Matches[1] }
    return 0
}
$cands = @((Get-Command java -All -ErrorAction SilentlyContinue | ForEach-Object Source)) +
         @(Get-ChildItem "C:\Program Files\Microsoft\jdk-*\bin\java.exe", "C:\Program Files\Eclipse Adoptium\*\bin\java.exe",
                         "C:\Program Files\Java\jdk-*\bin\java.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName)
$Java = $cands | Where-Object { $_ } | Select-Object -Unique | Where-Object { (Version-Java $_) -ge 17 } | Select-Object -First 1
if (-not $Java) {
    $Java = Get-ChildItem (Join-Path $Tools "java\*\bin\java.exe") -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
    if (-not $Java) {
        # Java 21 portable (Eclipse Temurin JRE): un zip en la carpeta del instalador, sin winget ni administrador
        Aviso "no hay Java 17 o mas nuevo (Freerouting no anda con Java 8): descargo Java 21 portable"
        $zip = Join-Path $Tools "jre21.zip"
        Write-Host "   ..  descargando unos 45 MB (1-2 minutos)"
        Invoke-WebRequest "https://api.adoptium.net/v3/binary/latest/21/ga/windows/x64/jre/hotspot/normal/eclipse" -OutFile $zip
        Expand-Archive -Path $zip -DestinationPath (Join-Path $Tools "java") -Force
        Remove-Item $zip
        $Java = Get-ChildItem (Join-Path $Tools "java\*\bin\java.exe") -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
    }
}
if ($Java) {
    [Environment]::SetEnvironmentVariable("JAVA", $Java, "User"); $env:JAVA = $Java
    Ok "JAVA=$Java (version $(Version-Java $Java)); el Java viejo del PATH no se toca"
} else { Aviso "no pude conseguir Java 21: bajalo de https://adoptium.net (Temurin 21) y volve a correr el script" }

Paso "3/8 Freerouting"
$Jar = Join-Path $Tools "freerouting-1.9.0.jar"
if (Test-Path $Jar) { Ok "ya descargado" }
else {
    Invoke-WebRequest "https://github.com/freerouting/freerouting/releases/download/v1.9.0/freerouting-1.9.0.jar" -OutFile $Jar
    Ok "descargado en $Jar"
}
[Environment]::SetEnvironmentVariable("FREEROUTING_JAR", $Jar, "User"); $env:FREEROUTING_JAR = $Jar
Ok "FREEROUTING_JAR=$Jar"

Paso "4/8 CadQuery (generador de cajas)"
$CajaEnv = Join-Path $Tools "caja"; $CajaPy = Join-Path $CajaEnv "Scripts\python.exe"
if (-not $Uvx) { Aviso "sin uv no se puede crear el entorno (paso 1)" }
elseif ((Test-Path $CajaPy) -and ($null -ne (Salida $CajaPy -c "import cadquery")) -and $script:Codigo -eq 0) { Ok "CadQuery ya instalado" }
else {
    $Uv = Join-Path (Split-Path $Uvx) "uv.exe"
    & $Uv venv --python 3.12 $CajaEnv
    & $Uv pip install --python $CajaPy cadquery
    $v = Salida $CajaPy -c "import cadquery; print(cadquery.__version__)"
    if ($script:Codigo -eq 0) { Ok "CadQuery $v instalado" } else { Aviso "CadQuery no quedo instalado: $v" }
}
if (Test-Path $CajaPy) { [Environment]::SetEnvironmentVariable("CAJA_PYTHON", $CajaPy, "User"); $env:CAJA_PYTHON = $CajaPy; Ok "CAJA_PYTHON=$CajaPy" }

Paso "5/8 KiCad con Python (modulo pcbnew)"
$kicads = Get-ChildItem "C:\Program Files\KiCad\*\bin\python.exe", "$env:LOCALAPPDATA\Programs\KiCad\*\bin\python.exe", "$env:USERPROFILE\KiCad\*\bin\python.exe" -ErrorAction SilentlyContinue |
    Sort-Object { $v = ($_.Directory.Parent.Name -split '\.') + @('0', '0'); [int]($v[0] -replace '\D', '') * 1000 + [int]($v[1] -replace '\D', '') } -Descending
$KiPy = $null
foreach ($k in $kicads) {
    $r = (Salida $k.FullName -c "import pcbnew; print(pcbnew.Version())").Trim()
    if ($script:Codigo -eq 0) { $KiPy = $k; Ok "KiCad $($k.Directory.Parent.Name): pcbnew $r"; break }
    else { Aviso "KiCad $($k.Directory.Parent.Name) no trae el modulo pcbnew de Python (las versiones nuevas lo quitan)" }
}
if ($KiPy) {
    $base = $KiPy.Directory.Parent.FullName
    [Environment]::SetEnvironmentVariable("KICAD_PYTHON", $KiPy.FullName, "User"); $env:KICAD_PYTHON = $KiPy.FullName
    foreach ($par in @(@("KICAD_FOOTPRINT_DIR", "share\kicad\footprints"), @("KICAD_SYMBOL_DIR", "share\kicad\symbols"))) {
        $d = Join-Path $base $par[1]; if (Test-Path $d) { [Environment]::SetEnvironmentVariable($par[0], $d, "User") }
    }
    Ok "KICAD_PYTHON=$($KiPy.FullName)"
} else {
    Aviso "ningun KiCad instalado sirve para los scripts de PCB. Instala KiCad 9 (convive con el que tenes): https://www.kicad.org/download/windows/ y volve a correr este script"
}

Paso "6/8 MCP de Fusion en la app de escritorio de Claude"
# la app normal guarda la config en %APPDATA%\Claude; la de Microsoft Store en %LOCALAPPDATA%\Packages\Claude_*\LocalCache\Roaming\Claude
$Cfgs = @(Get-ChildItem "$env:LOCALAPPDATA\Packages\Claude_*\LocalCache\Roaming\Claude\claude_desktop_config.json" -ErrorAction SilentlyContinue | ForEach-Object FullName)
$normal = Join-Path $env:APPDATA "Claude\claude_desktop_config.json"
if ((Test-Path $normal) -or $Cfgs.Count -eq 0) { $Cfgs += $normal }
if (-not $Uvx) { Aviso "sin uv no se puede registrar (paso 1)" }
else {
    foreach ($Cfg in $Cfgs) {
        if (Test-Path $Cfg) {
            Copy-Item $Cfg "$Cfg.backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
            $json = Get-Content $Cfg -Raw -Encoding UTF8 | ConvertFrom-Json
        } else { New-Item -ItemType Directory -Force -Path (Split-Path $Cfg) | Out-Null; $json = [pscustomobject]@{} }
        if (-not $json.PSObject.Properties["mcpServers"]) { $json | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([pscustomobject]@{}) }
        $srv = [pscustomobject]@{ command = $Uvx; args = @("--from", $McpFrom, "fusion360-mcp-server", "--mode", "socket") }
        if ($json.mcpServers.PSObject.Properties["fusion360"]) { $json.mcpServers.fusion360 = $srv } else { $json.mcpServers | Add-Member -NotePropertyName fusion360 -NotePropertyValue $srv }
        [IO.File]::WriteAllText($Cfg, ($json | ConvertTo-Json -Depth 50), (New-Object Text.UTF8Encoding $false))   # sin BOM: la app no lee JSON con BOM
        Ok "fusion360 registrado en $Cfg (copia de seguridad al lado)"
    }
    Ok "Reinicia la app de Claude (cerrala tambien desde la bandeja)."
}

Paso "7/8 Claude Code (plugin + MCP)"
if (Get-Command claude -ErrorAction SilentlyContinue) {
    claude plugin marketplace add LMPCdia/ElectronicsAndMechanicalSystem
    claude plugin install equipo-ingenieria@lmpc-ingenieria
    if ($Uvx) { claude mcp add fusion360 -s user -- $Uvx --from $McpFrom fusion360-mcp-server --mode socket }
    Ok "plugin y MCP registrados en Claude Code"
} else { Aviso "Claude Code (comando 'claude') no esta instalado: se salta. En la app de escritorio el plugin se agrega desde la seccion de plugins." }

Paso "8/8 Complementos de Fusion"
$AddIns = Join-Path $env:APPDATA "Autodesk\Autodesk Fusion 360\API\AddIns"
foreach ($d in @(@("fusion-watcher\FusionWatcher", "FusionWatcher"), @("fusion-mcp\Fusion360MCP", "Fusion360MCP"))) {
    $dst = Join-Path $AddIns $d[1]
    if (Test-Path (Join-Path $dst ($d[1] + ".py"))) { Ok "$($d[1]) ya esta en AddIns" }
    else { Copy-Item -Recurse -Force (Join-Path $Repo $d[0]) $dst; Ok "$($d[1]) copiado" }
}
Write-Host "`nListo. Falta solo en Fusion: Utilidades > Scripts y complementos > Complementos > ejecutar FusionWatcher y Fusion360MCP (tilda 'Ejecutar al iniciar')." -ForegroundColor Cyan
