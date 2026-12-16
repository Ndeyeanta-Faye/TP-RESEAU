# TP 6 : Partage de fichiers entre Windows et Linux avec SMB et Samba

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique
Licence 3 GLSI-C, année universitaire 2026-2027
Module : Services Réseaux Avancés, Dr. Kéba GUEYE
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_SMB_Samba_Ndeye_Anta_FAYE.pdf](Rapport_TP_SMB_Samba_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Environnement de travail](#1-environnement-de-travail)
- [2. Windows serveur SMB : préparation et partage](#2-windows-serveur-smb--préparation-et-partage)
  - [2.1. Passage du réseau en profil Privé](#21-passage-du-réseau-en-profil-privé)
  - [2.2. Vérification des versions de SMB](#22-vérification-des-versions-de-smb)
  - [2.3. Création des utilisateurs et du groupe](#23-création-des-utilisateurs-et-du-groupe)
  - [2.4. Partage du dossier](#24-partage-du-dossier)
  - [2.5. Pare-feu et port 445](#25-pare-feu-et-port-445)
- [3. Linux client SMB : accès au partage Windows](#3-linux-client-smb--accès-au-partage-windows)
  - [3.1. Installation du client SMB](#31-installation-du-client-smb)
  - [3.2. Accès au partage Windows](#32-accès-au-partage-windows)
- [4. Linux serveur Samba : création du partage](#4-linux-serveur-samba--création-du-partage)
  - [4.1. Installation de Samba](#41-installation-de-samba)
  - [4.2. Utilisateur et dossier partagé](#42-utilisateur-et-dossier-partagé)
  - [4.3. Déclaration du partage et erreur « valid user »](#43-déclaration-du-partage-et-erreur--valid-user-)
  - [4.4. Démarrage du service](#44-démarrage-du-service)
  - [4.5. Test local du partage](#45-test-local-du-partage)
- [5. Windows client : accès au partage Linux](#5-windows-client--accès-au-partage-linux)
  - [5.1. Connexion du lecteur réseau Z:](#51-connexion-du-lecteur-réseau-z)
  - [5.2. Partages du poste et déconnexion](#52-partages-du-poste-et-déconnexion)
  - [5.3. Vérification côté Linux](#53-vérification-côté-linux)
- [6. Analyse et bonnes pratiques](#6-analyse-et-bonnes-pratiques)
- [7. Difficultés rencontrées et solutions](#7-difficultés-rencontrées-et-solutions)
- [8. Bilan des vérifications](#8-bilan-des-vérifications)
- [Conclusion](#conclusion)

## Introduction

Le partage de fichiers en réseau permet à plusieurs postes d’accéder aux mêmes données sans les copier sur des supports amovibles. Dans les environnements Windows, ce service repose sur le protocole SMB (Server Message Block), qui fonctionne sur le port TCP 445. Sous Linux, la suite Samba implémente ce même protocole : elle permet à une machine Linux d’accéder aux partages Windows et, inversement, de partager ses propres dossiers avec des postes Windows.

Ce travail pratique comporte deux parties. Dans la première, le PC Windows joue le rôle de serveur SMB : nous préparons le réseau, créons des utilisateurs et un groupe, partageons un dossier, puis y accédons depuis une machine virtuelle Ubuntu avec smbclient. Dans la seconde, les rôles s’inversent : la machine Ubuntu devient serveur Samba et le poste Windows se connecte au partage Linux en ligne de commande.

## 1. Environnement de travail

Les deux machines sont sur le même réseau local 192.168.1.0/24. La machine virtuelle Ubuntu utilise une carte réseau en mode pont (accès par pont) afin d’obtenir une adresse sur ce réseau et d’être joignable depuis Windows.

| Machine | Rôle | Système | Adresse IP |
|---|---|---|---|
| DESKTOP-GIHEQUD (PC hôte) | Serveur SMB (partie 1), client (partie 2) | Windows 10 Pro | 192.168.1.42 (Wi-Fi) |
| antaUbuntu (VM VirtualBox) | Client SMB (partie 1), serveur Samba (partie 2) | Ubuntu 26.04.1 LTS, Samba 4.23.6 | 192.168.1.43 |

L’énoncé a été réalisé en classe sur Windows 11 avec d’autres adresses (192.168.1.4 et 192.168.1.22) ; les commandes sont identiques, seules les adresses et le numéro d’interface changent. Les comptes utilisés sont etudiant1 et etudiant2 (groupe GLSI) côté Windows et sambauser côté Linux.

## 2. Windows serveur SMB : préparation et partage

Les commandes de cette partie sont exécutées dans PowerShell lancé en administrateur.

### 2.1. Passage du réseau en profil Privé

Windows applique des règles de pare-feu différentes selon le profil du réseau. En profil Public, le partage de fichiers est considéré comme risqué et peut être bloqué. La commande Get-NetConnectionProfile montre que la connexion Wi-Fi (interface 14) est en profil Public ; Set-NetConnectionProfile la passe en profil Privé, adapté à un réseau de confiance.

```powershell
Get-NetConnectionProfile
Set-NetConnectionProfile -InterfaceIndex 14 -NetworkCategory Private
```

<p align="center"><img src="images/figure-01.png" width="750"><br><em>Figure 1 : passage de la connexion Wi-Fi en profil Privé</em></p>

### 2.2. Vérification des versions de SMB

SMB1 est une version ancienne du protocole, sans chiffrement et exploitée par des attaques connues comme le rançongiciel WannaCry (2017). La fonctionnalité SMB1Protocol est désactivée (State : Disabled) et la configuration du serveur confirme EnableSMB1Protocol à False et EnableSMB2Protocol à True. Le paramètre SMB2 couvre aussi SMB 3, qui apporte le chiffrement des échanges.

```powershell
Get-WindowsOptionalFeature -Online -FeatureName SMB1Protocol
Get-SmbServerConfiguration | Select-Object EnableSMB1Protocol, EnableSMB2Protocol
```

<p align="center"><img src="images/figure-02.png" width="750"><br><em>Figure 2 : SMB1 désactivé, SMB2/3 activé</em></p>

### 2.3. Création des utilisateurs et du groupe

Deux comptes locaux, etudiant1 et etudiant2, sont créés avec New-LocalUser. Le mot de passe est saisi de façon masquée avec Read-Host -AsSecureString plutôt qu’écrit en clair dans la commande, comme le faisait ConvertTo-SecureString -AsPlainText dans l’énoncé. Le groupe GLSI est ensuite créé et les deux comptes y sont ajoutés ; Get-LocalGroupMember confirme la composition du groupe.

```powershell
$pw = Read-Host "Mot de passe" -AsSecureString
New-LocalUser -Name "etudiant1" -Password $pw
New-LocalUser -Name "etudiant2" -Password $pw
New-LocalGroup -Name "GLSI" -Description "groupe de partage de ressources GLSI"
Add-LocalGroupMember -Group "GLSI" -Member "etudiant1"
Add-LocalGroupMember -Group "GLSI" -Member "etudiant2"
Get-LocalGroupMember -Group "GLSI"
```

<p align="center"><img src="images/figure-03.png" width="750"><br><em>Figure 3 : comptes etudiant1 et etudiant2 membres du groupe GLSI</em></p>

### 2.4. Partage du dossier

Le dossier C:\TP_SMB\Service_reseau est créé avec un fichier de test, bienvenue_windows.txt. L’accès à un partage Windows dépend de deux niveaux de droits : les droits du partage (New-SmbShare) et les droits NTFS du dossier. La commande icacls donne au groupe GLSI le droit de modification (M) sur le dossier et ses sous-éléments, puis New-SmbShare crée le partage Service_reseau en accès total pour etudiant1. Get-SmbShare liste le nouveau partage à côté des partages administratifs ADMIN$, C$ et IPC$.

Dans l’énoncé, le partage est créé sous le nom GLSI alors que la connexion depuis Linux vise //192.168.1.4/Service_reseau : ces deux noms doivent être identiques. Nous avons donc nommé le partage Service_reseau, comme dans la commande smbclient.

```powershell
New-Item -ItemType Directory C:\TP_SMB\Service_reseau
icacls C:\TP_SMB\Service_reseau /grant "GLSI:(OI)(CI)M"
New-SmbShare -Name "Service_reseau" -Path "C:\TP_SMB\Service_reseau" -FullAccess "etudiant1"
Get-SmbShare
Get-SmbShareAccess -Name "Service_reseau"
```

<p align="center"><img src="images/figure-04.png" width="750"><br><em>Figure 4 : création et vérification du partage Service_reseau</em></p>

### 2.5. Pare-feu et port 445

Les règles « Partage de fichiers et d’imprimantes » du pare-feu, dont SMB-Entrée, sont activées pour le profil Privé, et le service Serveur de Windows écoute sur le port TCP 445. Le poste est donc prêt à recevoir des connexions SMB. On remarque que ces règles étaient aussi actives pour le profil Public sur ce PC, ce qui n’est pas recommandé sur un réseau public.

<p align="center"><img src="images/figure-05.png" width="750"><br><em>Figure 5 : règles de pare-feu SMB et port 445 en écoute</em></p>

## 3. Linux client SMB : accès au partage Windows

### 3.1. Installation du client SMB

Après avoir vérifié l’accès à Internet, les paquets smbclient (client en ligne de commande, proche d’un client FTP) et cifs-utils (montage d’un partage SMB dans l’arborescence Linux avec mount -t cifs) sont installés. La suite du travail est faite dans un shell root.

```bash
ping -c 2 8.8.8.8
sudo apt install smbclient cifs-utils -y
sudo -i
```

<p align="center"><img src="images/figure-06.png" width="750"><br><em>Figure 6 : installation de smbclient et cifs-utils</em></p>

### 3.2. Accès au partage Windows

La commande nc -zv vérifie d’abord que le port 445 du PC Windows est joignable (« succeeded »). smbclient se connecte ensuite au partage Service_reseau avec le compte etudiant1. L’option -c enchaîne les commandes du client : ls liste le contenu du partage, get télécharge bienvenue_windows.txt vers Linux et put envoie le fichier depuis_linux.txt vers Windows. Le second ls montre que ce fichier est bien arrivé sur le partage Windows.

```bash
nc -zv 192.168.1.42 445
smbclient //192.168.1.42/Service_reseau -U etudiant1 -c 'ls; get bienvenue_windows.txt; put depuis_linux.txt; ls'
```

<p align="center"><img src="images/figure-07.png" width="750"><br><em>Figure 7 : lecture et écriture sur le partage Windows depuis Linux</em></p>

## 4. Linux serveur Samba : création du partage

### 4.1. Installation de Samba

Le paquet samba fournit le serveur smbd, et samba-common-bin les outils d’administration (testparm, smbpasswd, pdbedit). L’installation active automatiquement les services smbd et nmbd. La version installée est Samba 4.23.6.

```bash
apt install samba samba-common-bin -y
smbd --version
```

<p align="center"><img src="images/figure-08.png" width="750"><br><em>Figure 8 : installation de Samba</em></p>

### 4.2. Utilisateur et dossier partagé

L’utilisateur sambauser est créé avec useradd -M -s /usr/sbin/nologin : il n’a ni dossier personnel ni droit de connexion au système et sert uniquement à Samba. Le dossier /srv/samba/partagelinux lui appartient et reçoit les droits 2770 : lecture, écriture et accès pour le propriétaire et le groupe, rien pour les autres. Le bit setgid (le « s » de drwxrws---) fait hériter le groupe du dossier à tous les fichiers créés dedans.

Samba utilise sa propre base de mots de passe, distincte de celle de Linux. smbpasswd -a ajoute sambauser à cette base et smbpasswd -e active le compte ; pdbedit confirme que le compte existe (drapeau U, compte utilisateur normal).

```bash
useradd -M -s /usr/sbin/nologin sambauser
mkdir -p /srv/samba/partagelinux
chown sambauser:sambauser /srv/samba/partagelinux
chmod 2770 /srv/samba/partagelinux
smbpasswd -a sambauser
smbpasswd -e sambauser
pdbedit -L -v
```

<p align="center"><img src="images/figure-09.png" width="750"><br><em>Figure 9 : utilisateur sambauser et dossier partagé</em></p>

### 4.3. Déclaration du partage et erreur « valid user »

Le partage est déclaré par un bloc [partagelinux] ajouté à la fin de /etc/samba/smb.conf, après une copie de sauvegarde du fichier. En classe, la ligne avait été écrite valid user au lieu de valid users. Nous avons reproduit cette erreur : testparm affiche « Unknown parameter encountered » puis « Ignoring unknown parameter », mais charge quand même le fichier. La restriction d’accès à sambauser ne s’applique donc pas, sans que le service signale d’erreur bloquante.

<p align="center"><img src="images/figure-10.png" width="750"><br><em>Figure 10 : paramètre « valid user » inconnu et ignoré par testparm</em></p>

Après correction en valid users, testparm charge la configuration sans avertissement. Il affiche les paramètres effectifs du partage, en omettant ceux égaux à la valeur par défaut ou redondants : writable = yes équivaut à read only = No, et browseable et available sont déjà à yes par défaut.

```ini
# ajouté à la fin de /etc/samba/smb.conf
[partagelinux]
   comment = dossier partage par linux
   path = /srv/samba/partagelinux
   available = yes
   valid users = sambauser
   read only = no
   browseable = yes
   writable = yes
   create mask = 0660
   directory mask = 2770
```

<p align="center"><img src="images/figure-11.png" width="750"><br><em>Figure 11 : configuration du partage validée par testparm</em></p>

### 4.4. Démarrage du service

Le service smbd est redémarré pour prendre en compte la configuration et activé au démarrage. Il est actif (« ready to serve connections ») et écoute sur les ports TCP 445 (SMB direct) et 139 (SMB sur NetBIOS). Le pare-feu ufw de la machine est inactif, aucune règle supplémentaire n’est donc nécessaire.

```bash
testparm
systemctl restart smbd
systemctl enable smbd
systemctl status smbd
```

<p align="center"><img src="images/figure-12.png" width="750"><br><em>Figure 12 : service smbd actif sur les ports 445 et 139</em></p>

### 4.5. Test local du partage

Avant de passer à Windows, le partage est testé depuis la machine elle-même avec smbclient //localhost/partagelinux. La création du dossier testwindows réussit, et ls -l montre qu’il appartient à sambauser : Samba agit sur le disque avec l’identité de l’utilisateur authentifié.

```bash
smbclient //localhost/partagelinux -U sambauser -c 'mkdir testwindows; ls'
```

<p align="center"><img src="images/figure-13.png" width="750"><br><em>Figure 13 : test local du partage avec sambauser</em></p>

## 5. Windows client : accès au partage Linux

### 5.1. Connexion du lecteur réseau Z:

Depuis l’invite de commandes de Windows, la commande net use Z: \\192.168.1.43\partagelinux * /user:sambauser associe le partage Linux à la lettre Z: ; l’astérisque fait demander le mot de passe Samba au lieu de l’écrire dans la commande. Le dossier testlinux est ensuite créé sur Z: avec un fichier depuis_windows.txt. La commande dir Z:\ montre que le volume s’appelle partagelinux et contient testlinux, créé depuis Windows, et testwindows, créé lors du test local.

```bat
ping 192.168.1.43
net use Z: \\192.168.1.43\partagelinux * /user:sambauser
net use
mkdir Z:\testlinux
dir Z:\
```

<p align="center"><img src="images/figure-14.png" width="750"><br><em>Figure 14 : contenu du partage Linux vu depuis Windows (lecteur Z:)</em></p>

Le même accès peut se faire graphiquement en tapant \\192.168.1.43\partagelinux dans la barre d’adresse de l’Explorateur de fichiers.

### 5.2. Partages du poste et déconnexion

La commande net share liste les partages proposés par le poste Windows, dont Service_reseau créé dans la première partie. Le lecteur Z: est enfin déconnecté avec net use Z: /delete ; net use confirme qu’il ne reste aucune connexion.

<p align="center"><img src="images/figure-15.png" width="750"><br><em>Figure 15 : partages du poste Windows (net share)</em></p>

```bat
net share
net use Z: /delete
```

<p align="center"><img src="images/figure-16.png" width="750"><br><em>Figure 16 : déconnexion du lecteur réseau</em></p>

### 5.3. Vérification côté Linux

Sur le serveur, ls -lR confirme la présence de testlinux et de depuis_windows.txt. Le fichier a les droits -rw-rw---- (0660) et le dossier drwxrws--- (2770) : ce sont les valeurs de create mask et directory mask du partage. Le signe + indique une ACL POSIX, que Samba utilise pour conserver les droits demandés par le client Windows. Le journal de smbd montre l’ouverture et la fermeture des sessions de sambauser.

<p align="center"><img src="images/figure-17.png" width="750"><br><em>Figure 17 : fichiers créés depuis Windows vus sur le serveur Linux</em></p>

## 6. Analyse et bonnes pratiques

- Deux niveaux de droits sous Windows : l’accès effectif est la combinaison la plus restrictive entre les droits du partage et les droits NTFS. Ici etudiant2 est membre de GLSI, qui a le droit de modification NTFS, mais seul etudiant1 figure dans les droits du partage : etudiant2 serait refusé. Pour ouvrir le partage à tout le groupe, il faudrait utiliser -FullAccess "GLSI".
- Mot de passe Samba distinct : sous Linux, un compte doit être ajouté avec smbpasswd -a pour se connecter en SMB, même s’il existe déjà dans le système.
- Utilisateur de service : un compte sans shell ni dossier personnel (nologin) limite les risques si son mot de passe Samba est compromis.
- Versions du protocole : SMB1 doit rester désactivé. SMB 3 permet en plus de chiffrer les échanges (paramètre smb encrypt = required côté Samba).
- Exposition réseau : le port 445 ne doit pas être ouvert sur Internet ni sur un réseau public. Le profil Privé et la restriction valid users limitent l’accès aux utilisateurs prévus.
- Vérification : testparm doit être lancé après chaque modification de smb.conf, car une faute de frappe dans un paramètre est seulement ignorée et ne bloque pas le démarrage.

## 7. Difficultés rencontrées et solutions

- Nom de partage incohérent dans l’énoncé (GLSI dans New-SmbShare, Service_reseau dans smbclient). Solution : un seul nom, Service_reseau, utilisé des deux côtés.
- Échec d’authentification de etudiant1 (NT_STATUS_LOGON_FAILURE). Le journal de sécurité de Windows (événement 4625, sous-statut 0xC000006A) indiquait un mot de passe incorrect, et non un compte inconnu ou un problème de pare-feu. Solution : redéfinition du mot de passe avec Set-LocalUser, avec double saisie pour éviter les fautes de frappe.
- Première saisie de smbpasswd refusée (« Mismatch - password unchanged ») car les deux saisies différaient. Solution : nouvelle saisie.
- Paramètre valid user mal orthographié : détecté par testparm et corrigé en valid users.

## 8. Bilan des vérifications

| Vérification | Résultat |
|---|---|
| Profil réseau Windows | Wi-Fi passé de Public à Privé |
| Versions SMB | SMB1 désactivé, SMB2/3 activé |
| Utilisateurs et groupe Windows | etudiant1 et etudiant2 membres de GLSI |
| Partage Windows | Service_reseau créé, port 445 en écoute |
| Accès Linux vers Windows | nc réussi, smbclient : ls, get et put réussis |
| Serveur Samba | Samba 4.23.6, testparm OK, smbd actif (445, 139) |
| Erreur valid user | Signalée par testparm puis corrigée |
| Test local | Dossier testwindows créé par sambauser |
| Accès Windows vers Linux | Lecteur Z: monté, testlinux et fichier créés, puis déconnexion |

## Conclusion

Ce travail pratique nous a permis de mettre en place un partage de fichiers dans les deux sens entre Windows et Linux grâce au protocole SMB. Côté Windows, nous avons préparé le réseau, vérifié que seules les versions récentes du protocole sont actives, créé des comptes et un groupe, puis partagé un dossier en distinguant droits de partage et droits NTFS. La machine Ubuntu a pu lire et écrire dans ce partage avec smbclient.

Côté Linux, Samba a permis de partager un dossier avec un utilisateur dédié, une base de mots de passe propre et des masques de droits contrôlés. Le poste Windows y a accédé comme à un lecteur réseau. Les difficultés rencontrées, comme un mot de passe refusé diagnostiqué grâce au journal de sécurité ou un paramètre mal orthographié détecté par testparm, ont montré l’importance des outils de vérification avant de conclure qu’un service fonctionne.
