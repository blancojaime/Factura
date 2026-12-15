<# Detiene JB-Personal (tarea y procesos de la carpeta de instalacion). Uso: -Dir <carpeta> [-Quitar] (-Quitar elimina la tarea y la regla de firewall) #>
param([Parameter(Mandatory=$true)][string]$Dir, [switch]$Quitar, [int]$Puerto = 8765)
$ErrorActionPreference = 'SilentlyContinue'
Stop-ScheduledTask -TaskName 'JB-Personal'
Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($Dir, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
# cualquier proceso que siga escuchando en el puerto (p. ej. una version anterior instalada en otra carpeta)
Get-NetTCPConnection -LocalPort $Puerto -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
Start-Sleep -Seconds 1
if ($Quitar) {
    Unregister-ScheduledTask -TaskName 'JB-Personal' -Confirm:$false
    Get-NetFirewallRule -DisplayName 'JB-Personal' | Remove-NetFirewallRule
}
