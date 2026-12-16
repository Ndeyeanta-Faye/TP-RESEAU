# TP 7 : PME SMARTTECH, intégration de Kea, DNS, SSH, RDP, noVNC et SMB/Samba

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique
Licence 3 GLSI-C, année universitaire 2026-2027
Module : Services Réseaux Avancés, Dr. Kéba GUEYE
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_SMARTTECH_Ndeye_Anta_FAYE.pdf](Rapport_TP_SMARTTECH_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Architecture et plan d’adressage](#1-architecture-et-plan-dadressage)
- [2. DHCP avec Kea](#2-dhcp-avec-kea)
- [3. DNS avec BIND9 et règle NRPT](#3-dns-avec-bind9-et-règle-nrpt)
- [4. SSH par clé uniquement](#4-ssh-par-clé-uniquement)
- [5. Bureaux à distance : RDP et noVNC](#5-bureaux-à-distance--rdp-et-novnc)
- [6. Partage « Direction » sur PC-WIN](#6-partage--direction--sur-pc-win)
- [7. Samba sur srv et matrice des droits](#7-samba-sur-srv-et-matrice-des-droits)
  - [7.1 Matrice des droits](#71-matrice-des-droits)
  - [7.2 Script idempotent appliquer-matrice.py](#72-script-idempotent-appliquer-matricepy)
- [8. Preuve du chiffrement par tcpdump](#8-preuve-du-chiffrement-par-tcpdump)
- [9. Tests automatisés](#9-tests-automatisés)
- [10. Démonstration : ajout d’un utilisateur en direct](#10-démonstration--ajout-dun-utilisateur-en-direct)
- [11. Organisation du dépôt](#11-organisation-du-dépôt)
- [12. Restauration du PC Windows](#12-restauration-du-pc-windows)
- [13. Difficultés rencontrées et solutions](#13-difficultés-rencontrées-et-solutions)
- [Conclusion](#conclusion)

## Introduction

La PME SMARTTECH souhaite un petit système d’information cohérent sous le domaine glsi.lan : un serveur Linux (srv) fournit l’adressage DHCP, la résolution de noms, l’accès SSH, les bureaux à distance et des partages de fichiers ; un poste Windows (PC-WIN) partage un dossier réservé à la direction ; un client Linux (cli-linux) consomme ces services et sert de poste de contrôle.

Ce TP reprend les services étudiés séparément dans les TP précédents (Kea, BIND9, SSH, RDP, VNC/noVNC, SMB/Samba) et les intègre avec des contraintes plus strictes : Kea ne doit jamais écouter sur la carte en pont, SSH uniquement par clé, SMB3 minimum avec signature obligatoire, chiffrement imposé sur le partage de la direction, aucun accès invité, et des droits décrits dans un seul fichier YAML appliqué par un script idempotent. Une commande unique, lancée sur cli-linux, vérifie l’ensemble et produit le rapport de tests.

## 1. Architecture et plan d’adressage

<p align="center"><img src="images/figure-01.png" width="750"><br><em>Figure 1 : schéma de l’architecture SMARTTECH</em></p>

Toutes les machines communiquent sur le réseau VirtualBox « hôte uniquement » 192.168.56.0/24, dont le serveur DHCP intégré de VirtualBox a été désactivé pour laisser Kea seul maître de l’adressage. srv garde une seconde carte en pont, uniquement pour l’accès à Internet (mises à jour, redirecteurs DNS) : aucun service DHCP n’y est proposé.

| Machine | Nom DNS | Interface | Adresse | Rôle |
|---|---|---|---|---|
| PC-WIN (hôte Windows) | pc-win.glsi.lan | VirtualBox Host-Only Ethernet Adapter | 192.168.56.1 (fixe) | Partage SMB « Direction », clients ssh, mstsc et navigateur |
| srv (VM antasrv) | srv.glsi.lan, alias fichiers et bureau | enp0s8 (hôte uniquement) | 192.168.56.10 (fixe) | Kea, BIND9, SSH, Samba, xrdp, noVNC |
| srv (VM antasrv) | - | enp0s3 (pont) | DHCP de la box | Accès Internet uniquement, Kea n’y écoute pas |
| cli-linux (VM antaclilinux) | cli-linux.glsi.lan | enp0s3 (hôte uniquement) | 192.168.56.50 (réservation Kea) | Client, montage de Direction, tests |

| Paramètre | Valeur |
|---|---|
| Réseau | 192.168.56.0/24, sans passerelle (réseau interne) |
| Domaine | glsi.lan, zone inverse 56.168.192.in-addr.arpa |
| Serveur DNS distribué | 192.168.56.10 |
| Plage dynamique Kea | 192.168.56.100 à 192.168.56.150 |
| Réservation | 08:00:27:56:00:50 → 192.168.56.50 (cli-linux) |
| Alias | fichiers.glsi.lan et bureau.glsi.lan → srv.glsi.lan |

Les machines virtuelles portent les noms antasrv et antaclilinux dans VirtualBox, tandis que leurs noms d’hôte et leurs noms DNS respectent l’énoncé (srv et cli-linux). Les adresses MAC des cartes hôte uniquement ont été fixées pour rendre la réservation Kea reproductible.

<p align="center"><img src="images/figure-02.png" width="750"><br><em>Figure 2 : réseau hôte uniquement de VirtualBox (DHCP désactivé) et cartes des deux VMs</em></p>

## 2. DHCP avec Kea

Kea 3.0 est configuré dans /etc/kea/kea-dhcp4.conf avec une seule interface : "enp0s8/192.168.56.10". Le serveur ouvre donc son socket uniquement sur l’adresse hôte uniquement ; la carte en pont n’apparaît nulle part dans la configuration. Le sous-réseau 192.168.56.0/24 distribue le DNS 192.168.56.10, le nom de domaine et la liste de recherche glsi.lan, sans option routers. La réservation par adresse MAC attribue 192.168.56.50 et le nom cli-linux au client.

Au démarrage, la carte enp0s8 apparaît tardivement. Un fichier d’attente (config/attente-reseau.conf) ajouté à kea-dhcp4-server, smbd et novnc les fait démarrer après network-online.target et les relance en cas d’échec, et NetworkManager attend la carte jusqu’à 120 secondes. Côté client, cli-linux réessaie le DHCP indéfiniment, ce qui permet de démarrer les VMs dans n’importe quel ordre.

<p align="center"><img src="images/figure-03.png" width="750"><br><em>Figure 3 : adresses de srv, interface de Kea, socket UDP 67 lié à 192.168.56.10 et bail attribué à cli-linux</em></p>

<p align="center"><img src="images/figure-04.png" width="750"><br><em>Figure 4 : cli-linux reçoit 192.168.56.50, le DNS 192.168.56.10 et le domaine glsi.lan</em></p>

## 3. DNS avec BIND9 et règle NRPT

BIND9 héberge la zone directe glsi.lan et la zone inverse 56.168.192.in-addr.arpa. On y trouve les enregistrements A et PTR de srv, pc-win et cli-linux, ainsi que les alias CNAME fichiers et bureau vers srv. Les transferts de zone sont interdits, la version de BIND est masquée et la récursion n’est autorisée qu’au réseau local et au réseau hôte uniquement.

| Nom | Type | Valeur |
|---|---|---|
| srv.glsi.lan | A / PTR | 192.168.56.10 |
| pc-win.glsi.lan | A / PTR | 192.168.56.1 |
| cli-linux.glsi.lan | A / PTR | 192.168.56.50 |
| fichiers.glsi.lan | CNAME | srv.glsi.lan. |
| bureau.glsi.lan | CNAME | srv.glsi.lan. |

<p align="center"><img src="images/figure-05.png" width="750"><br><em>Figure 5 : résolution directe, inverse et des alias depuis cli-linux</em></p>

Windows ne doit pas envoyer toutes ses requêtes vers srv : seule la zone glsi.lan (et sa zone inverse) est concernée. Deux règles NRPT (Name Resolution Policy Table), marquées du commentaire SMARTTECH, redirigent .glsi.lan et 56.168.192.in-addr.arpa vers 192.168.56.10, sans toucher au DNS du Wi-Fi.

<p align="center"><img src="images/figure-06.png" width="750"><br><em>Figure 6 : règles NRPT et résolution de bureau.glsi.lan, pc-win.glsi.lan et de l’inverse de 192.168.56.50 sous Windows</em></p>

## 4. SSH par clé uniquement

Le fichier /etc/ssh/sshd_config.d/10-smarttech.conf impose l’authentification par clé publique (AuthenticationMethods publickey), désactive les mots de passe et le clavier interactif, interdit la connexion root, limite à trois essais et à 30 secondes de délai de connexion, et coupe le transfert X11. Les clés ed25519 du poste Windows et de l’utilisateur anta de cli-linux sont déposées dans ~/.ssh/authorized_keys de anta sur srv.

<p align="center"><img src="images/figure-07.png" width="750"><br><em>Figure 7 : connexion par clé depuis Windows et cli-linux, refus du mot de passe et de root, configuration appliquée</em></p>

## 5. Bureaux à distance : RDP et noVNC

Les deux bureaux sont joignables par le nom bureau.glsi.lan. Pour le RDP, xrdp écoute uniquement sur 192.168.56.10:3389, en TLS (security_layer=tls, TLS 1.2 et 1.3) avec un certificat au nom de bureau.glsi.lan, et ouvre une session XFCE après authentification PAM du compte Linux. Le serveur RDP de GNOME, essayé d’abord, a été abandonné car la connexion depuis le client Windows échouait systématiquement lors du transfert vers la session graphique.

<p align="center"><img src="images/figure-08.png" width="600"><br><em>Figure 8 : session XFCE ouverte par mstsc sur bureau.glsi.lan (xrdp)</em></p>

Pour noVNC, TigerVNC sert l’écran :2 uniquement sur localhost (port 5902 fermé depuis le réseau, vérifié par les tests), protégé par un mot de passe VNC. Le service websockify sert l’interface web /opt/noVNC sur 192.168.56.10:6080 et relaie le flux vers localhost:5902. Le navigateur ouvre http://bureau.glsi.lan:6080/vnc.html.

<p align="center"><img src="images/figure-09.png" width="600"><br><em>Figure 9 : bureau de srv affiché dans Edge par noVNC via bureau.glsi.lan:6080</em></p>

## 6. Partage « Direction » sur PC-WIN

Le script windows/Configurer-PCWIN.ps1, lancé en administrateur, réalise toute la configuration Windows de façon idempotente : règles NRPT, SMB1 désactivé, SMB2/3 actif et signature exigée, groupe local Direction_GLSI et compte smb_direction (mot de passe aléatoire), dossier C:\SMARTTECH\Direction, droits NTFS sans héritage (Administrateurs et SYSTEM en contrôle total, Direction_GLSI en modification), partage Direction avec chiffrement exigé et énumération basée sur l’accès, et règle de pare-feu autorisant le port 445 uniquement depuis 192.168.56.0/24. Les identifiants du compte sont écrits dans un fichier lisible seulement par l’utilisatrice, puis copiés sur cli-linux ; ils n’apparaissent ni dans le dépôt ni dans les captures.

<p align="center"><img src="images/figure-10.png" width="750"><br><em>Figure 10 : exécution du script Configurer-PCWIN.ps1</em></p>

<p align="center"><img src="images/figure-11.png" width="750"><br><em>Figure 11 : partage Direction (chiffrement, accès par groupe) et versions SMB de PC-WIN</em></p>

Sur cli-linux, la ligne de /etc/fstab monte //pc-win.glsi.lan/Direction sur /mnt/direction en SMB 3.1.1 chiffré (option seal), avec un fichier d’identifiants /root/.smarttech/pcwin-direction.cred en mode 600. L’option x-systemd.automount monte le partage au premier accès, ce qui évite de bloquer le démarrage si PC-WIN n’est pas joignable.

<p align="center"><img src="images/figure-12.png" width="750"><br><em>Figure 12 : montage permanent de Direction sur cli-linux par le nom pc-win.glsi.lan</em></p>

## 7. Samba sur srv et matrice des droits

La section [global] de smb.conf durcit le serveur : écoute uniquement sur lo et enp0s8, hosts allow limité à 127.0.0.1 et 192.168.56.0/24, port 445 seul (NetBIOS désactivé), SMB3 minimum, signature obligatoire, map to guest = Never et restrict anonymous = 2. Le partage homes donne à chacun un dossier personnel accessible à lui seul. Les partages projets et direction sont générés à partir de la matrice dans /etc/samba/smarttech-partages.conf, inclus par smb.conf ; direction reçoit server smb encrypt = required.

<p align="center"><img src="images/figure-13.png" width="750"><br><em>Figure 13 : paramètres de sécurité globaux de Samba (testparm)</em></p>

<p align="center"><img src="images/figure-14.png" width="750"><br><em>Figure 14 : partages homes, projets et direction générés</em></p>

### 7.1 Matrice des droits

| Utilisateur | Groupes | projets | direction | homes |
|---|---|---|---|---|
| bouki | glsi | écriture | aucun | son dossier uniquement |
| toto | glsi | écriture | aucun | son dossier uniquement |
| dg | glsi, direction | écriture | écriture (chiffrement obligatoire) | son dossier uniquement |

La matrice est décrite dans spec/matrice-droits.yaml : groupes, utilisateurs et droits par partage (ecriture, lecture ou aucun). Un droit donné directement à un utilisateur est prioritaire ; sinon il reçoit le meilleur droit de ses groupes.

<p align="center"><img src="images/figure-15.png" width="750"><br><em>Figure 15 : fichier spec/matrice-droits.yaml</em></p>

### 7.2 Script idempotent appliquer-matrice.py

Le script scripts/appliquer-matrice.py lit la matrice et met le système en conformité : création ou mise à jour des groupes et des utilisateurs Linux (sans shell de connexion), création des comptes Samba avec un mot de passe aléatoire stocké dans un fichier 600 réservé à anta (utilisé par les tests), dossiers personnels en 700, ACL POSIX des partages (rwx ou r-x par utilisateur, avec ACL par défaut pour les nouveaux fichiers), puis génération du fichier des partages, vérification par testparm et rechargement de smbd. Relancé sans modification, il affiche « Aucun changement : tout était déjà à jour. »

<p align="center"><img src="images/figure-16.png" width="750"><br><em>Figure 16 : application de la matrice puis seconde exécution sans changement (idempotence)</em></p>

## 8. Preuve du chiffrement par tcpdump

Pour prouver le chiffrement du partage direction, un fichier contenant le texte CONFIDENTIEL-DIRECTION-SMARTTECH est envoyé puis relu par dg pendant une capture tcpdump du port 445 sur cli-linux, puis on cherche ce texte dans la capture. Avant : le chiffrement est volontairement repassé à if_required sur direction ; le texte apparaît 2 fois en clair (envoi et relecture). Après : la matrice est réappliquée (server smb encrypt = required) ; le texte n’apparaît plus, les échanges sont des messages SMB3 chiffrés (en-tête de transformation 0xFD 'SMB').

<p align="center"><img src="images/figure-17.png" width="750"><br><em>Figure 17 : avant, chiffrement non exigé : le contenu du fichier est lisible dans la capture</em></p>

<p align="center"><img src="images/figure-18.png" width="750"><br><em>Figure 18 : après, chiffrement exigé : 0 occurrence du texte dans la capture</em></p>

## 9. Tests automatisés

Sur cli-linux, la commande unique ./lancer-tests.sh (dans /opt/smarttech/tests) exécute tests_smarttech.py avec les droits root. Le script récupère la matrice depuis srv par SSH (clé de anta), génère un test par ligne de la matrice, et vérifie aussi le DHCP, le DNS, SSH, les ports, le refus des invités, la signature et le chiffrement par analyse de captures tcpdump, ainsi que le montage de Direction. Il écrit un rapport Markdown et renvoie un code d’erreur si un seul test échoue.

| Section | Ce qui est vérifié | Tests |
|---|---|---|
| 1. DHCP | Adresse réservée, bail dynamique, DNS et domaine reçus, Kea lié uniquement à 192.168.56.10 | 5 |
| 2. DNS | A et PTR de srv, pc-win, cli-linux ; alias fichiers et bureau ; résolveur local | 9 |
| 3. SSH | Clé acceptée, mot de passe refusé, root refusé | 3 |
| 4. Ports | 22, 53, 445, 3389, 6080 et 445 de PC-WIN ouverts ; 139 et 5902 fermés ; page noVNC ; écoute Samba | 10 |
| 5. Matrice | Lecture/écriture par utilisateur et partage, dossiers personnels et refus des dossiers des autres | 12 |
| 6. Invités | Liste anonyme, accès sans identifiants ou avec guest refusés sur projets et direction | 5 |
| 7. Sécurité SMB | SMB 2.1 refusé, paramètres testparm, signature et chiffrement prouvés par capture | 9 |
| 8. Montage PC-WIN | Montage cifs 3.1.1 seal, fichier d’identifiants 600, écriture, ligne fstab | 5 |
| Total |  | 58 |

Résultat obtenu : 58/58, de façon répétée, y compris après un redémarrage à froid des deux VMs et en démarrant cli-linux avant srv. Le rapport complet est enregistré dans tests/rapport-tests.md.

<p align="center"><img src="images/figure-19.png" width="750"><br><em>Figure 19 : tests, sections 1 à 4</em></p>

<p align="center"><img src="images/figure-20.png" width="750"><br><em>Figure 20 : tests, sections 5 à 7</em></p>

<p align="center"><img src="images/figure-21.png" width="750"><br><em>Figure 21 : tests, fin de la section 7, section 8 et résultat 58/58</em></p>

Rapport de tests complet : [tests/rapport-tests.md](tests/rapport-tests.md).

## 10. Démonstration : ajout d’un utilisateur en direct

Pour la démonstration, on ajoute un utilisateur dans la matrice, on applique et on relance les tests ; les nouvelles lignes de test apparaissent automatiquement.

- Démarrer antasrv, puis antaclilinux (l’ordre n’est pas obligatoire, cli-linux attend le DHCP).
- Sur srv : sudo nano /opt/smarttech/spec/matrice-droits.yaml, ajouter par exemple un utilisateur khady dans le groupe glsi.
- Sur srv : sudo /opt/smarttech/scripts/appliquer-matrice.py (création du compte Linux, du compte Samba et régénération des partages).
- Sur cli-linux : cd /opt/smarttech/tests && ./lancer-tests.sh.

<p align="center"><img src="images/figure-22.png" width="750"><br><em>Figure 22 : ajout de khady dans la matrice et application</em></p>

<p align="center"><img src="images/figure-23.png" width="750"><br><em>Figure 23 : les tests générés incluent khady : 62/62</em></p>

## 11. Organisation du dépôt

Toutes les configurations utiles sont versionnées dans le dossier du TP. Aucun mot de passe n’y figure : les fichiers d’identifiants (*.cred) sont créés sur les machines et exclus par .gitignore.

| Chemin | Contenu |
|---|---|
| spec/matrice-droits.yaml | Matrice des droits (source unique) |
| scripts/appliquer-matrice.py | Application idempotente de la matrice sur srv |
| tests/lancer-tests.sh, tests/tests_smarttech.py | Commande de test unique sur cli-linux |
| tests/rapport-tests.md | Dernier rapport de tests (58/58) |
| windows/Configurer-PCWIN.ps1, windows/Restaurer-PCWIN.ps1 | Configuration et restauration de PC-WIN |
| config/kea | kea-dhcp4.conf |
| config/bind | named.conf.local, named.conf.options, zones glsi.lan et inverse |
| config/samba | smb.conf et exemple de smarttech-partages.conf généré |
| config/ssh | 10-smarttech.conf (durcissement) et sshd_config |
| config/bureau | xrdp.ini, session XFCE, TigerVNC et service noVNC |
| config/reseau, config/cli-linux, config/attente-reseau.conf | Réseau de srv et de cli-linux, montage fstab, attente du réseau |

Fichiers principaux : [matrice](spec/matrice-droits.yaml), [script d’application](scripts/appliquer-matrice.py), [tests](tests/tests_smarttech.py), [Configurer-PCWIN.ps1](windows/Configurer-PCWIN.ps1), [Restaurer-PCWIN.ps1](windows/Restaurer-PCWIN.ps1), [dossier config](config).

## 12. Restauration du PC Windows

Le script windows/Restaurer-PCWIN.ps1, lancé en administrateur, défait tout ce que Configurer-PCWIN.ps1 a ajouté : suppression des règles NRPT SMARTTECH, du partage Direction et du dossier C:\SMARTTECH, du compte smb_direction et du groupe Direction_GLSI, de la règle de pare-feu, retour de RequireSecuritySignature à sa valeur par défaut, et suppression facultative du fichier d’identifiants. Il sera exécuté à la fin des démonstrations en classe ; le réseau hôte uniquement de VirtualBox peut ensuite retrouver son DHCP si besoin.

## 13. Difficultés rencontrées et solutions

- Kea refusait d’ouvrir un fichier de baux au nom personnalisé : AppArmor n’autorise que /var/lib/kea/kea-leases4.csv. Solution : nom par défaut, et fichier de configuration en root:_kea 640.
- Au démarrage, Kea, smbd et websockify démarraient avant l’apparition de enp0s8 (Kea en échec, smbd seulement sur localhost). Solution : drop-in systemd d’attente du réseau avec relance automatique, et délai d’attente de la carte dans NetworkManager.
- Les deux VMs gardaient un resolv.conf du TP DNS pointant vers l’ancienne adresse. Solution : retour au résolveur systemd-resolved et DNS fourni par la connexion hôte uniquement.
- cli-linux n’obtenait pas d’adresse s’il démarrait avant srv. Solution : réessais DHCP illimités.
- smbclient ne permet pas de désactiver la signature ou le chiffrement en SMB3 : les tests de sécurité utilisent donc testparm et l’analyse des captures (messages 0xFE signés ou 0xFD chiffrés).
- Le RDP de GNOME acceptait l’identifiant puis annulait la connexion lors du transfert vers la session. Solution : xrdp avec session XFCE, après ajout du paquet dbus-x11 nécessaire à une seconde session.
- Le renommage de la VM srv échouait tant que son clone lié tournait. Solution : arrêter les deux VMs avant le renommage.

## Conclusion

Ce TP a permis d’intégrer en un ensemble cohérent les services vus séparément : Kea distribue l’adressage uniquement sur le réseau interne, BIND9 publie les noms de glsi.lan, Windows les résout par une règle NRPT ciblée, SSH n’accepte que les clés, et les bureaux à distance sont accessibles par un nom unique. Côté fichiers, PC-WIN et srv appliquent les mêmes principes : SMB3, signature, chiffrement là où les données sont sensibles, aucun invité et des droits par groupe.

L’élément le plus important est la reproductibilité : la matrice YAML décrit les droits, un script idempotent les applique, et une commande unique vérifie tout, en générant ses tests depuis la même matrice. Ajouter un utilisateur devient une modification d’une ligne suivie de deux commandes, et la capture tcpdump apporte une preuve concrète que le chiffrement est réellement appliqué.
