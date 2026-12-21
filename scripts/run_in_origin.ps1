param([string]$Py = "", [string]$Args = "")
if (-not $Py) {
    Write-Error "Usage: run_in_origin.ps1 -Py <absolute path to a .py script> [-Args '-c path\to\config.json']"
    exit 1
}
# Runs the given Python script inside a RUNNING Origin via COM.
# NOTE: shut the Origin MCP bridge down first (origin_bridge_shutdown), or
# the bridge inside Origin silently blocks COM `run -pyf` of user scripts.
# Execute() returns while the script keeps running inside Origin - poll the
# script's own log for its completion marker afterwards.
$cmd = "run -pyf `"$Py $Args`";"
$app = New-Object -ComObject "Origin.ApplicationSI"
$app.Execute($cmd)
