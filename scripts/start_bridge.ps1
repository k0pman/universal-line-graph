param([string]$BridgePy = "")
# Restarts the Origin MCP bridge inside a RUNNING Origin (does not close
# Origin).  This script blocks while the bridge serves (that is success, not
# a hang) - launch it in the background and confirm afterwards:
#   netstat -ano | Select-String ":47631"   ->  127.0.0.1:47631 LISTENING  <Origin64 PID>
#   MCP origin_ping                          ->  connected
if (-not $BridgePy) {
    $candidates = @(
        "$env:LOCALAPPDATA\OriginLab\Apps\Origin MCP Bridge Start\start_bridge.py",
        "$env:APPDATA\OriginLab\Apps\Origin MCP Bridge Start\start_bridge.py"
    )
    $BridgePy = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $BridgePy) {
    Write-Error "Origin MCP bridge launcher not found. Pass -BridgePy <path to start_bridge.py>."
    exit 1
}
$log = Join-Path $PSScriptRoot "bridge_launch.log"
function W($m) { Add-Content -Path $log -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
W "start; pid=$PID"
try {
    $app = New-Object -ComObject "Origin.ApplicationSI"
    W "COM created"
    $r = $app.Execute("run -pyf `"$BridgePy`";")
    W "Execute returned: $r"
} catch {
    W "ERROR: $($_.Exception.Message)"
}
W "end"
