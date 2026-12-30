param(
    [string]$Py = "",
    [Alias("Args")]
    [string]$ScriptArgs = ""
)
if (-not $Py) {
    Write-Error "Usage: run_in_origin.ps1 -Py <absolute path to a .py script> [-ScriptArgs '-c path\to\config.json']"
    exit 1
}
# Runs the given Python script inside a RUNNING Origin via COM.
#
# NOTE 1: shut the Origin MCP bridge down first (origin_bridge_shutdown), or
# the bridge inside Origin silently blocks COM `run -pyf` of user scripts.
# NOTE 2: `run -pyf "script.py -c config.json"` does NOT accept arguments in
# Origin (it returns False and runs nothing).  When arguments are given we
# write a tiny wrapper that sets sys.argv and calls runpy, then run the
# wrapper with a plain `run -pyf "<wrapper>"`.
# NOTE 3: Execute() returns while the script keeps running inside Origin -
# poll the script's own log (out/build.log) for its completion marker.
function PyStr([string]$s) {
    return '"' + ($s -replace '\\', '\\' -replace '"', '\"') + '"'
}
$target = $Py
if ($ScriptArgs) {
    $argv = @()
    if ($ScriptArgs -match '^\s*-c\s+(.+)$') {
        $argv = @('-c', ($Matches[1].Trim() -replace '^["'']|["'']$', ''))
    } else {
        $argv = @($ScriptArgs -split '\s+' | Where-Object { $_ })
    }
    $argvPy = ($argv | ForEach-Object { PyStr $_ }) -join ', '
    $wrapper = Join-Path $env:TEMP ("ulg_run_{0}.py" -f [guid]::NewGuid().ToString('N'))
    $code = "import runpy, sys`nsys.argv = [" + (PyStr $Py) + (", " + $argvPy) + "]`nrunpy.run_path(" + (PyStr $Py) + ", run_name='__main__')`n"
    Set-Content -Path $wrapper -Value $code -Encoding UTF8
    $target = $wrapper
}
$cmd = "run -pyf `"$target`";"
$app = New-Object -ComObject "Origin.ApplicationSI"
$app.Execute($cmd)
