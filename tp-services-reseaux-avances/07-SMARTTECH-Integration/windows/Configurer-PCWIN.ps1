#Requires -RunAsAdministrator
<#
  Configurer-PCWIN.ps1 - SMARTTECH (glsi.lan) : configuration de PC-WIN
  ----------------------------------------------------------------------
  1. Résolution des noms glsi.lan par une règle NRPT ciblée vers srv (192.168.56.10)
  2. SMB : SMBv1 désactivé, SMB2/3 actif, signature exigée
  3. Groupe Direction_GLSI + utilisateur smb_direction (mot de passe aléatoire)
  4. Dossier C:\SMARTTECH\Direction : droits NTFS + partage "Direction"
  5. Pare-feu : SMB entrant autorisé uniquement depuis 192.168.56.0/24

  Relançable sans erreur ni doublon. Aucun mot de passe affiché :
  celui de smb_direction est écrit dans un fichier d'identifiants protégé
  (lisible par l'utilisateur courant seulement), copié ensuite sur cli-linux.
  Usage (PowerShell administrateur) :
    .\Configurer-PCWIN.ps1 -CredFile C:\Users\<moi>\.smarttech\pcwin-direction.cred
#>
param(
    [Parameter(Mandatory)] [string] $CredFile,
    [string] $Dossier   = "C:\SMARTTECH\Direction",
    [string] $Partage   = "Direction",
    [string] $Groupe    = "Direction_GLSI",
    [string] $Compte    = "smb_direction",
    [string] $DnsSrv    = "192.168.56.10",
    [string] $Reseau    = "192.168.56.0/24"
)
$ErrorActionPreference = "Stop"
# Noms locaux (FR/EN) obtenus à partir des SID bien connus
$Admins = (New-Object Security.Principal.SecurityIdentifier "S-1-5-32-544").Translate([Security.Principal.NTAccount]).Value
$TousLeMonde = (New-Object Security.Principal.SecurityIdentifier "S-1-1-0").Translate([Security.Principal.NTAccount]).Value
function Etape($t) { Write-Host "`n== $t" -ForegroundColor Cyan }

Etape "1. Règle NRPT : *.glsi.lan -> $DnsSrv"
foreach ($ns in ".glsi.lan", "56.168.192.in-addr.arpa") {
    $r = Get-DnsClientNrptRule | Where-Object { $_.Namespace -contains $ns }
    if ($r) { Set-DnsClientNrptRule -Name $r.Name -NameServers $DnsSrv }
    else    { Add-DnsClientNrptRule -Namespace $ns -NameServers $DnsSrv -Comment "SMARTTECH" | Out-Null }
}
Clear-DnsClientCache
Get-DnsClientNrptRule | Where-Object Comment -eq "SMARTTECH" | Format-Table Namespace, NameServers -AutoSize

Etape "2. Protocoles SMB"
Set-SmbServerConfiguration -EnableSMB1Protocol $false -EnableSMB2Protocol $true `
    -RequireSecuritySignature $true -Force
Get-SmbServerConfiguration | Format-List EnableSMB1Protocol, EnableSMB2Protocol, RequireSecuritySignature

Etape "3. Groupe $Groupe et utilisateur $Compte"
if (-not (Get-LocalGroup -Name $Groupe -ErrorAction SilentlyContinue)) {
    New-LocalGroup -Name $Groupe -Description "SMARTTECH - accès au partage Direction" | Out-Null
}
$nouveauMdp = $null
if (-not (Get-LocalUser -Name $Compte -ErrorAction SilentlyContinue)) {
    $nouveauMdp = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 20 | ForEach-Object { [char]$_ }) + "#9a"
    $sec = ConvertTo-SecureString $nouveauMdp -AsPlainText -Force
    New-LocalUser -Name $Compte -Password $sec -PasswordNeverExpires -UserMayNotChangePassword `
        -Description "SMARTTECH - compte d'accès au partage Direction" | Out-Null
}
if (-not (Get-LocalGroupMember -Group $Groupe | Where-Object Name -like "*\$Compte")) {
    Add-LocalGroupMember -Group $Groupe -Member $Compte
}
Get-LocalGroupMember -Group $Groupe | Format-Table Name, ObjectClass -AutoSize

if ($nouveauMdp) {
    # Fichier d'identifiants au format mount.cifs, lisible par l'utilisateur qui lance le script seulement
    $proprio = (Get-CimInstance Win32_ComputerSystem).UserName
    New-Item -ItemType Directory -Force (Split-Path $CredFile) | Out-Null
    Set-Content -Path $CredFile -Encoding ASCII -Value @("username=$Compte", "password=$nouveauMdp", "domain=$env:COMPUTERNAME")
    icacls $CredFile /inheritance:r /grant:r "${proprio}:(R,W)" | Out-Null
    $nouveauMdp = $null
    Write-Host "Identifiants écrits dans $CredFile (accès : $proprio uniquement)"
}

Etape "4. Dossier $Dossier et partage $Partage"
New-Item -ItemType Directory -Force $Dossier | Out-Null
if (-not (Test-Path "$Dossier\LISEZMOI.txt")) {
    Set-Content "$Dossier\LISEZMOI.txt" "Partage Direction de PC-WIN (SMARTTECH)" -Encoding ASCII
}
# NTFS : héritage coupé ; Administrateurs et SYSTEM en contrôle total, le groupe en modification.
icacls $Dossier /inheritance:r /grant:r "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" "${Groupe}:(OI)(CI)M" | Out-Null
if (-not (Get-SmbShare -Name $Partage -ErrorAction SilentlyContinue)) {
    New-SmbShare -Name $Partage -Path $Dossier -ChangeAccess $Groupe -FullAccess $Admins `
        -Description "SMARTTECH - Direction" -FolderEnumerationMode AccessBased | Out-Null
}
# Droits de partage : uniquement le groupe (modifier) et les administrateurs ; jamais Tout le monde.
Revoke-SmbShareAccess -Name $Partage -AccountName $TousLeMonde -Force -ErrorAction SilentlyContinue | Out-Null
Grant-SmbShareAccess  -Name $Partage -AccountName $Groupe -AccessRight Change -Force | Out-Null
Set-SmbShare -Name $Partage -EncryptData $true -Force
Get-SmbShareAccess -Name $Partage | Format-Table AccountName, AccessControlType, AccessRight -AutoSize
icacls $Dossier

Etape "5. Pare-feu : SMB entrant depuis $Reseau uniquement"
$regle = "SMARTTECH - SMB depuis le reseau hote uniquement"
if (-not (Get-NetFirewallRule -DisplayName $regle -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $regle -Direction Inbound -Protocol TCP -LocalPort 445 `
        -RemoteAddress $Reseau -Action Allow -Profile Any | Out-Null
}
Get-NetFirewallRule -DisplayName $regle | Format-Table DisplayName, Enabled, Profile, Action -AutoSize

Write-Host "`nPC-WIN configuré." -ForegroundColor Green
