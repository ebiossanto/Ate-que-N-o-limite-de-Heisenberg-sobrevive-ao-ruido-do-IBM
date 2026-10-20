# Status do laboratório: espaço em disco, ferramentas instaladas, integrações.
$ErrorActionPreference = 'SilentlyContinue'

# Renova o PATH a partir do registro (máquina + usuário) para ver ferramentas recém-instaladas
$machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
$env:Path = "$machinePath;$userPath"

Write-Host "=== ARMAZENAMENTO ==="
Get-PSDrive -PSProvider FileSystem |
    Where-Object { $_.Name -in @('C','D','F') } |
    Select-Object Name,
        @{N='UsadoGB';E={[math]::Round($_.Used/1GB,1)}},
        @{N='LivreGB';E={[math]::Round($_.Free/1GB,1)}} |
    Format-Table -AutoSize

Write-Host "=== FERRAMENTAS ==="
$tools = [ordered]@{
    'git'   = 'git --version'
    'gh'    = 'gh --version'
    'python'= 'python --version'
    'node'  = 'node --version'
    'npm'   = 'npm --version'
    'pwsh'  = 'pwsh --version'
    'uv'    = 'uv --version'
    'code'  = 'code --version'
}
foreach ($k in $tools.Keys) {
    $v = cmd /c "$($tools[$k]) 2>&1" | Select-Object -First 1
    if ($LASTEXITCODE -eq 0 -and $v) { Write-Host ("{0,-8} OK   {1}" -f $k, $v) }
    else { Write-Host ("{0,-8} --   nao encontrado" -f $k) }
}

Write-Host ""
Write-Host "=== GITHUB ==="
cmd /c "gh auth status 2>&1"
