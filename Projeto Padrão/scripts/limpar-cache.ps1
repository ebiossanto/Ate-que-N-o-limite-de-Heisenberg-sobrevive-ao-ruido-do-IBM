# Limpa caches recriáveis em D:\lab\cache para liberar espaço.
# Seguro para rodar a qualquer momento — caches são recriados sob demanda.

$ErrorActionPreference = 'Stop'
$cacheRoot = 'D:\lab\cache'

if (-not (Test-Path $cacheRoot)) {
    Write-Host "Nenhum cache encontrado em $cacheRoot — nada a limpar."
    return
}

$antes = (Get-ChildItem $cacheRoot -Recurse -File -ErrorAction SilentlyContinue |
    Measure-Object -Property Length -Sum).Sum
$antesGB = [math]::Round($antes / 1GB, 2)

Get-ChildItem $cacheRoot -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "Removendo cache: $($_.Name)"
    Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
}

$depois = (Get-ChildItem $cacheRoot -Recurse -File -ErrorAction SilentlyContinue |
    Measure-Object -Property Length -Sum).Sum
$depoisGB = [math]::Round($depois / 1GB, 2)
$liberado = [math]::Round(($antes - $depois) / 1GB, 2)

Write-Host ""
Write-Host "Cache antes: $antesGB GB | depois: $depoisGB GB | liberado: $liberado GB"

$livre = [math]::Round((Get-PSDrive D).Free / 1GB, 1)
Write-Host "Disco D: com $livre GB livres."
