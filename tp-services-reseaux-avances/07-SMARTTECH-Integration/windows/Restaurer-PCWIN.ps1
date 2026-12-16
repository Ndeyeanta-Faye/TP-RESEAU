#Requires -RunAsAdministrator
<#
  Restaurer-PCWIN.ps1 - remet PC-WIN dans son état d'avant le TP SMARTTECH
  Supprime : règles NRPT SMARTTECH, partage Direction, dossier C:\SMARTTECH,
  utilisateur smb_direction, groupe Direction_GLSI, règle de pare-feu SMARTTECH,
  fichier d'identifiants. Rétablit la signature SMB non obligatoire (valeur par défaut).
  SMBv1 reste désactivé (c'est la bonne valeur, avant comme après).
  Relançable : ce qui est déjà supprimé est simplement ignoré.
#>
param(
    [string] $CredFile = "",
    [string] $Dossier  = "C:\SMARTTECH",
    [string] $Partage  = "Direction",
    [string] $Groupe   = "Direction_GLSI",
    [string] $Compte   = "smb_direction"
)
function Fait($t) { Write-Host "  - $t" }

Get-DnsClientNrptRule | Where-Object Comment -eq "SMARTTECH" | ForEach-Object {
    Remove-DnsClientNrptRule -Name $_.Name -Force; Fait "règle NRPT $($_.Namespace) supprimée" }
Clear-DnsClientCache

if (Get-SmbShare -Name $Partage -ErrorAction SilentlyContinue) {
    Remove-SmbShare -Name $Partage -Force; Fait "partage $Partage supprimé" }
if (Test-Path $Dossier) { Remove-Item -Recurse -Force $Dossier; Fait "dossier $Dossier supprimé" }
if (Get-LocalUser -Name $Compte -ErrorAction SilentlyContinue) {
    Remove-LocalUser -Name $Compte; Fait "utilisateur $Compte supprimé" }
if (Get-LocalGroup -Name $Groupe -ErrorAction SilentlyContinue) {
    Remove-LocalGroup -Name $Groupe; Fait "groupe $Groupe supprimé" }
Get-NetFirewallRule -DisplayName "SMARTTECH*" -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-NetFirewallRule -Name $_.Name; Fait "règle de pare-feu $($_.DisplayName) supprimée" }
Set-SmbServerConfiguration -RequireSecuritySignature $false -Force
Fait "signature SMB : valeur par défaut"
if ($CredFile -and (Test-Path $CredFile)) { Remove-Item -Force $CredFile; Fait "fichier d'identifiants supprimé" }

Write-Host "PC-WIN remis en état." -ForegroundColor Green
