# Rapport de tests SMARTTECH

Date : 16/12/2026 14:30:49 - machine : cli-linux - résultat : **58/58**


## 1. DHCP (Kea)

| Test | Résultat |
|---|---|
| enp0s3 a reçu l'adresse réservée 192.168.56.50 | OK |
| l'adresse est attribuée dynamiquement (bail DHCP) | OK |
| DNS reçu par DHCP : 192.168.56.10 | OK |
| domaine reçu par DHCP : glsi.lan | OK |
| Kea n'écoute que sur la carte hôte uniquement (jamais sur le pont) | OK |

## 2. DNS (zone glsi.lan)

| Test | Résultat |
|---|---|
| srv.glsi.lan -> 192.168.56.10 | OK |
| inverse 192.168.56.10 -> srv.glsi.lan. | OK |
| pc-win.glsi.lan -> 192.168.56.1 | OK |
| inverse 192.168.56.1 -> pc-win.glsi.lan. | OK |
| cli-linux.glsi.lan -> 192.168.56.50 | OK |
| inverse 192.168.56.50 -> cli-linux.glsi.lan. | OK |
| alias fichiers.glsi.lan -> srv.glsi.lan. | OK |
| alias bureau.glsi.lan -> srv.glsi.lan. | OK |
| le résolveur de cli-linux résout bureau.glsi.lan | OK |

## 3. SSH par clé uniquement

| Test | Résultat |
|---|---|
| connexion par clé anta@srv.glsi.lan | OK |
| connexion par mot de passe refusée | OK |
| connexion root refusée | OK |

## 4. Ports et services

| Test | Résultat |
|---|---|
| SSH : srv.glsi.lan:22 ouvert | OK |
| DNS : srv.glsi.lan:53 ouvert | OK |
| SMB : srv.glsi.lan:445 ouvert | OK |
| RDP : bureau.glsi.lan:3389 ouvert | OK |
| noVNC : bureau.glsi.lan:6080 ouvert | OK |
| SMB de PC-WIN : pc-win.glsi.lan:445 ouvert | OK |
| NetBIOS : srv.glsi.lan:139 fermé | OK |
| VNC brut (seulement via noVNC) : srv.glsi.lan:5902 fermé | OK |
| page noVNC http://bureau.glsi.lan:6080/vnc.html | OK |
| Samba n'écoute que sur le réseau hôte uniquement et en local | OK |

## 5. Matrice des droits (tests générés depuis spec/matrice-droits.yaml)

| Test | Résultat |
|---|---|
| projets    bouki    écriture : lecture OK, écriture OK | OK |
| projets    toto     écriture : lecture OK, écriture OK | OK |
| projets    dg       écriture : lecture OK, écriture OK | OK |
| direction  bouki    aucun    : accès refusé | OK |
| direction  toto     aucun    : accès refusé | OK |
| direction  dg       écriture : lecture OK, écriture OK | OK |
| homes      bouki    écrit dans son dossier personnel | OK |
| homes      bouki    n'accède pas au dossier de toto | OK |
| homes      toto     écrit dans son dossier personnel | OK |
| homes      toto     n'accède pas au dossier de dg | OK |
| homes      dg       écrit dans son dossier personnel | OK |
| homes      dg       n'accède pas au dossier de bouki | OK |

## 6. Accès invité / anonyme refusé

| Test | Résultat |
|---|---|
| liste des partages en anonyme refusée | OK |
| projets sans identifiants refusé | OK |
| projets avec le compte guest refusé | OK |
| direction sans identifiants refusé | OK |
| direction avec le compte guest refusé | OK |

## 7. Sécurité SMB et chiffrement de [direction]

| Test | Résultat |
|---|---|
| SMB 2.1 refusé (SMB3 minimum) | OK |
| smb.conf [global] server signing = mandatory | OK |
| smb.conf [global] server min protocol = SMB3 | OK |
| smb.conf [global] map to guest = Never | OK |
| smb.conf [direction] server smb encrypt = required | OK |
| tcpdump projets : contenu lisible en clair (témoin non chiffré) | OK |
| tcpdump projets : 36 messages SMB2 signés, 0 non signés | OK |
| tcpdump direction : chiffrement imposé par le serveur (28 messages chiffrés) | OK |
| tcpdump direction : contenu du fichier illisible | OK |

## 8. Partage Direction de PC-WIN monté sur cli-linux

| Test | Résultat |
|---|---|
| /mnt/direction monté depuis //pc-win.glsi.lan/Direction | OK |
| montage en SMB 3.1.1 chiffré (seal) | OK |
| identifiants protégés (fichier root, mode 600) | OK |
| écriture puis suppression d'un fichier sur Direction | OK |
| montage permanent déclaré dans /etc/fstab | OK |
