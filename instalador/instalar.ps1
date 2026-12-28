param([string]$Paso, [string]$Destino)
$ErrorActionPreference = 'Stop'
$nota = Join-Path $Destino 'simhub.txt'

function Buscar-SimHub {
    $candidatos = @()
    if (Test-Path -LiteralPath $nota) { $candidatos += (Get-Content -LiteralPath $nota -Encoding UTF8 | Select-Object -First 1) }
    $candidatos += $env:SIMHUB_INSTALL_PATH
    foreach ($raiz in 'HKLM:\SOFTWARE\WOW6432Node', 'HKLM:\SOFTWARE', 'HKCU:\SOFTWARE') {
        $candidatos += Get-ItemProperty "$raiz\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
            Where-Object { $_.DisplayName -like 'SimHub*' } | ForEach-Object { $_.InstallLocation }
    }
    $candidatos += "${env:ProgramFiles(x86)}\SimHub", "$env:ProgramFiles\SimHub"
    foreach ($c in $candidatos) {
        if ($c -and (Test-Path -LiteralPath (Join-Path $c 'SimHubWPF.exe'))) { return $c.TrimEnd('\') }
    }
    return $null
}

# Con permisos de administrador, SimHub deja de entenderse con el programa del volante y con la telemetria de los juegos.
# Si esta ventana los tiene, se le pide al Explorador que lo abra el, que va sin ellos.
function Abrir-SimHub([string]$simhub) {
    $exe = Join-Path $simhub 'SimHubWPF.exe'
    $yo = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if ($yo.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { Start-Process -FilePath explorer.exe -ArgumentList "`"$exe`"" }
    else { Start-Process -FilePath $exe -WorkingDirectory $simhub }
}

function Cerrar-SimHub {
    while ($abierto = Get-Process -Name SimHubWPF -ErrorAction SilentlyContinue) {
        $ruta = $abierto | ForEach-Object { $_.Path } | Where-Object { $_ } | Select-Object -First 1
        if ($ruta) { Set-Content -LiteralPath $nota -Value (Split-Path $ruta) -Encoding UTF8 }
        Write-Host ''
        Write-Host 'SimHub esta abierto. Cierralo del todo: boton derecho en su icono, junto al reloj, y Salir.'
        [void](Read-Host 'Cuando este cerrado, pulsa Intro')
        Start-Sleep -Seconds 1
    }
}

# El spotter de una version anterior que se haya quedado abierto. Solo los programas de nuestra carpeta.
function Cerrar-Spotter {
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object { $_.ExecutablePath -like '*\SpotterIA\*' -and $_.CommandLine -match 'spotter\.py|ventana\.py|arrancar\.py|clonador_proceso\.py' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

$dlls = 'SpotterIA.dll', 'SpotterIA.Piezas.dll'

function Copiar-Dlls([string]$simhub) {
    try {
        foreach ($dll in $dlls) { Copy-Item -LiteralPath (Join-Path $Destino $dll) -Destination (Join-Path $simhub $dll) -Force }
    } catch [System.UnauthorizedAccessException] {
        Write-Host 'Windows te pedira permiso para copiar el plugin en la carpeta de SimHub. Acepta.'
        $ordenes = ($dlls | ForEach-Object { "copy /y `"$(Join-Path $Destino $_)`" `"$(Join-Path $simhub $_)`"" }) -join ' & '
        Start-Process cmd.exe -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList "/c $ordenes"
    }
    foreach ($dll in $dlls) {
        $final = Join-Path $simhub $dll
        if (-not (Test-Path -LiteralPath $final) -or (Get-FileHash -LiteralPath $final).Hash -ne (Get-FileHash -LiteralPath (Join-Path $Destino $dll)).Hash) {
            throw "El plugin no se ha copiado en la carpeta de SimHub. Si has aceptado el permiso, mira si tu antivirus ha bloqueado $dll y permitelo."
        }
    }
}

function Instalar-Plugin {
    $simhub = Buscar-SimHub
    if (-not $simhub) {
        Write-Host 'No encuentro donde esta instalado SimHub.'
        $simhub = (Read-Host 'Pega aqui la carpeta de SimHub (la que contiene SimHubWPF.exe)').Trim('"', ' ').TrimEnd('\')
        if (-not $simhub -or -not (Test-Path -LiteralPath (Join-Path $simhub 'SimHubWPF.exe'))) { throw 'En esa carpeta no esta SimHub.' }
    }
    Set-Content -LiteralPath $nota -Value $simhub -Encoding UTF8
    Write-Host "SimHub: $simhub"
    Cerrar-SimHub

    # La copia se hace desde la carpeta del usuario, ya sin la marca de "descargado de Internet".
    Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $Destino 'instalar.ps1') -Force
    Unblock-File -LiteralPath (Join-Path $Destino 'instalar.ps1')
    foreach ($dll in $dlls) {
        if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $dll))) { throw "Falta $dll. Puede que lo haya borrado tu antivirus: permitelo, extrae otra vez el ZIP y repite." }
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $dll) -Destination (Join-Path $Destino $dll) -Force
        Unblock-File -LiteralPath (Join-Path $Destino $dll)
    }
    Copiar-Dlls $simhub
    Write-Host 'Plugin copiado. Abriendo SimHub...'
    Abrir-SimHub $simhub
}

function Buscar-AssettoCorsa {
    $bibliotecas = @()
    foreach ($clave in 'HKCU:\Software\Valve\Steam', 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam') {
        $p = Get-ItemProperty $clave -ErrorAction SilentlyContinue
        if ($p) { $bibliotecas += $p.SteamPath, $p.InstallPath }
    }
    $bibliotecas += "${env:ProgramFiles(x86)}\Steam", $env:SPOTTER_STEAM
    foreach ($b in @($bibliotecas | Where-Object { $_ })) {
        $lista = Join-Path $b 'steamapps/libraryfolders.vdf'
        if (Test-Path -LiteralPath $lista) {
            $bibliotecas += [regex]::Matches((Get-Content -LiteralPath $lista -Raw), '"path"\s+"([^"]+)"') |
                ForEach-Object { $_.Groups[1].Value.Replace('\\', '\') }
        }
    }
    foreach ($b in @($bibliotecas | Where-Object { $_ })) {
        $juego = Join-Path $b 'steamapps/common/assettocorsa'
        if (Test-Path -LiteralPath (Join-Path $juego 'acs.exe')) { return (Get-Item -LiteralPath $juego).FullName }
    }
    return $null
}

function Instalar-Assetto {
    $juego = Buscar-AssettoCorsa
    if (-not $juego) {
        Write-Host 'No encuentro Assetto Corsa. Todo lo demas funciona igual.'
        $juego = (Read-Host 'Si lo tienes, pega aqui su carpeta (la que contiene acs.exe). Si no, pulsa Intro').Trim('"', ' ').TrimEnd('\')
        if (-not $juego) { return }
        if (-not (Test-Path -LiteralPath (Join-Path $juego 'acs.exe'))) { Write-Host 'Ahi no esta Assetto Corsa. Lo dejo sin instalar.'; return }
    }
    $apps = Join-Path $juego 'apps/lua'
    $app = Join-Path $apps 'SpotterIA'
    New-Item -ItemType Directory -Force -Path $app | Out-Null
    Copy-Item -Path (Join-Path $PSScriptRoot 'assettocorsa/SpotterIA/*') -Destination $app -Force
    Get-ChildItem -LiteralPath $app | Unblock-File
    Set-Content -LiteralPath (Join-Path $Destino 'assettocorsa.txt') -Value $app -Encoding UTF8
    Write-Host "Assetto Corsa: $juego"
    if (-not (Test-Path -LiteralPath (Join-Path $juego 'extension'))) {
        Write-Host 'Aviso: no veo Custom Shaders Patch. Sin el, la IA aconseja pero no puede poner el reglaje sola.'
    }
}

# Lo llama el propio programa cuando una actualizacion cambia el plugin. No hay nadie mirando una ventana: no pregunta nada.
function Actualizar-Plugin {
    $error_ = Join-Path $Destino 'plugin_error.txt'
    Remove-Item -LiteralPath $error_ -ErrorAction SilentlyContinue
    $simhub = Buscar-SimHub
    $exe = Join-Path $simhub 'SimHubWPF.exe'
    try {
        Start-Process -FilePath $exe -ArgumentList '-exit' -WorkingDirectory $simhub
        for ($i = 0; $i -lt 60 -and (Get-Process -Name SimHubWPF -ErrorAction SilentlyContinue); $i++) { Start-Sleep -Seconds 1 }
        if (Get-Process -Name SimHubWPF -ErrorAction SilentlyContinue) { throw 'SimHub no se ha cerrado. Cierralo tu y vuelve a intentarlo.' }
        Copiar-Dlls $simhub
    } catch {
        Set-Content -LiteralPath $error_ -Value $_.Exception.Message -Encoding UTF8
    }
    Abrir-SimHub $simhub
}

try {
    if ($Paso -eq 'actualizar') { Actualizar-Plugin } elseif ($Paso -eq 'cerrar') { Cerrar-SimHub; Cerrar-Spotter } elseif ($Paso -eq 'assetto') { Instalar-Assetto } else { Instalar-Plugin }
    exit 0
} catch {
    Write-Host $_.Exception.Message
    exit 1
}
