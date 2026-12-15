# TP 4 : Déploiement et pilotage d’un serveur DHCP avec Kea

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique  
Licence 3 GLSI-C, année universitaire 2026-2027  
Module : Services Réseaux Avancés, Dr. Kéba GUEYE  
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_DHCP_Kea_Ndeye_Anta_FAYE.pdf](Rapport_TP_DHCP_Kea_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Environnement de travail](#1-environnement-de-travail)
  - [1.1. Architecture du TP](#11-architecture-du-tp)
  - [1.2. État réseau initial du serveur](#12-état-réseau-initial-du-serveur)
- [2. Installation de Kea](#2-installation-de-kea)
  - [2.1. Installation des paquets](#21-installation-des-paquets)
  - [2.2. Vérification de la version et du service](#22-vérification-de-la-version-et-du-service)
  - [2.3. Passage en réseau interne et adresse fixe](#23-passage-en-réseau-interne-et-adresse-fixe)
- [3. Configuration de kea-dhcp4](#3-configuration-de-kea-dhcp4)
  - [3.1. Sauvegarde de la configuration initiale](#31-sauvegarde-de-la-configuration-initiale)
  - [3.2. Fichier de configuration JSON](#32-fichier-de-configuration-json)
  - [3.3. Réservation d’adresse par adresse MAC](#33-réservation-dadresse-par-adresse-mac)
  - [3.4. Validation de la syntaxe et redémarrage](#34-validation-de-la-syntaxe-et-redémarrage)
- [4. Tests depuis les postes clients](#4-tests-depuis-les-postes-clients)
  - [4.1. Obtention d’une adresse par Client 1](#41-obtention-dune-adresse-par-client-1)
  - [4.2. Observation du cycle DORA](#42-observation-du-cycle-dora)
  - [4.3. Journalisation et fichier des baux](#43-journalisation-et-fichier-des-baux)
  - [4.4. Vérification de la réservation (Client 2)](#44-vérification-de-la-réservation-client-2)
- [5. Bascule vers le backend MySQL](#5-bascule-vers-le-backend-mysql)
  - [5.1. Création de la base de données](#51-création-de-la-base-de-données)
  - [5.2. Initialisation du schéma avec kea-admin](#52-initialisation-du-schéma-avec-kea-admin)
  - [5.3. Modification de la configuration](#53-modification-de-la-configuration)
  - [5.4. Redémarrage et vérification du backend](#54-redémarrage-et-vérification-du-backend)
  - [5.5. Baux enregistrés dans MySQL](#55-baux-enregistrés-dans-mysql)
- [6. Pilotage par l’API REST](#6-pilotage-par-lapi-rest)
  - [6.1. Activation du Control Agent](#61-activation-du-control-agent)
  - [6.2. Interrogation des baux actifs (lease4-get-all)](#62-interrogation-des-baux-actifs-lease4-get-all)
  - [6.3. Récupération de la configuration active (config-get)](#63-récupération-de-la-configuration-active-config-get)
  - [6.4. Ajout d’une réservation à chaud](#64-ajout-dune-réservation-à-chaud)
- [7. Difficultés rencontrées et solutions](#7-difficultés-rencontrées-et-solutions)
- [8. Bilan des vérifications](#8-bilan-des-vérifications)
- [Conclusion](#conclusion)

## Introduction

Dans un réseau, chaque poste a besoin d’une adresse IP, d’un masque, d’une passerelle et de serveurs DNS pour communiquer. Configurer ces paramètres à la main sur chaque machine est long et source d’erreurs. Le protocole DHCP (Dynamic Host Configuration Protocol) automatise cette tâche : un serveur attribue ces paramètres aux clients pour une durée limitée, appelée bail.

Ce travail pratique porte sur Kea, le serveur DHCP développé par l’ISC pour succéder à isc-dhcp-server, aujourd’hui en fin de vie. Kea se configure au format JSON, peut enregistrer ses baux dans un fichier ou dans une base de données (MySQL, PostgreSQL) et se pilote à chaud grâce à une API REST.

Le TP consiste à installer kea-dhcp4-server, à configurer un sous-réseau avec une plage d’adresses et une réservation par adresse MAC, à valider la configuration, à observer le cycle DORA depuis un poste client, à vérifier que le poste réservé reçoit toujours la même adresse, puis à basculer le stockage des baux vers MySQL et à interroger les baux actifs au moyen de l’API REST.

## 1. Environnement de travail

### 1.1. Architecture du TP

Le TP est réalisé dans VirtualBox avec trois machines virtuelles reliées par un réseau interne nommé « labdhcp ». Ce réseau isolé évite que le serveur Kea distribue des adresses sur le réseau domestique. Le serveur est d’abord placé en mode pont pour télécharger les paquets, puis basculé sur le réseau interne.

| Machine | Rôle | Système | Adresse MAC | Adresse IP |
|---|---|---|---|---|
| antaUbuntu | Serveur DHCP Kea et MySQL | Ubuntu 26.04.1 LTS | 08:00:27:16:6e:32 | 192.168.10.1 (fixe) |
| Client 1 | Client à adresse dynamique | Tiny Core Linux (live) | 08:00:27:26:4a:39 | 192.168.10.100 (plage) |
| Client 2 | Client à adresse réservée | Tiny Core Linux (live) | 08:00:27:c1:8a:75 | 192.168.10.50 (réservation) |

Le plan d’adressage est le suivant : réseau 192.168.10.0/24, plage distribuée de 192.168.10.100 à 192.168.10.200, passerelle 192.168.10.1, serveurs DNS 1.1.1.1 et 8.8.8.8, nom de domaine lab.local et durée de bail de 3600 secondes (renouvellement à 900 s, rebind à 1800 s).

Les postes clients devaient d’abord fonctionner sous Ubuntu en session live, mais la machine hôte ne dispose que de 8 Go de mémoire, ce qui ne permettait pas de faire tourner trois environnements de bureau en même temps. Les clients ont donc été démarrés sur Tiny Core Linux, une distribution live très légère (256 Mo de mémoire) qui intègre le client DHCP udhcpc.

### 1.2. État réseau initial du serveur

Avant toute modification, l’interface enp0s3 du serveur est en mode pont et reçoit l’adresse 192.168.1.43 du réseau domestique. Cette connexion sert uniquement à installer les paquets.

<p align="center"><img src="images/figure-01.png" width="750"><br><em>Figure 1 : interfaces et routes du serveur avant le TP</em></p>

## 2. Installation de Kea

### 2.1. Installation des paquets

La première tentative de mise à jour a échoué parce que l’horloge de la machine virtuelle avait un jour de retard : les fichiers Release des dépôts étaient considérés comme « pas encore valables ». Après remise à l’heure du système, les paquets kea-dhcp4-server, kea-ctrl-agent, kea-admin, mysql-server et tshark (version en ligne de commande de Wireshark) ont été installés depuis les dépôts Ubuntu.

<p align="center"><img src="images/figure-02.png" width="750"><br><em>Figure 2 : fin de l’installation de Kea, MySQL et tshark</em></p>

### 2.2. Vérification de la version et du service

La commande kea-dhcp4 -V indique la version 3.0.3. Contrairement à la version 2.4 présentée dans le cours, seul le backend Memfile est intégré : dans Kea 3.0, le support de MySQL est fourni par une bibliothèque de greffons séparée (libdhcp_mysql.so), dont la présence a été vérifiée dans /usr/lib/x86_64-linux-gnu/kea/hooks. Le service kea-dhcp4-server est actif et activé au démarrage.

<p align="center"><img src="images/figure-03.png" width="750"><br><em>Figure 3 : version de Kea et état du service</em></p>

### 2.3. Passage en réseau interne et adresse fixe

Une fois les paquets installés, la carte réseau du serveur et celles des clients ont été rattachées au réseau interne « labdhcp ». Un serveur DHCP devant avoir une adresse fixe, une connexion NetworkManager « lan-dhcp » attribue l’adresse statique 192.168.10.1/24 à l’interface enp0s3.

<p align="center"><img src="images/figure-04.png" width="750"><br><em>Figure 4 : adresse fixe 192.168.10.1/24 sur enp0s3</em></p>

## 3. Configuration de kea-dhcp4

### 3.1. Sauvegarde de la configuration initiale

Le fichier d’origine /etc/kea/kea-dhcp4.conf, fourni avec de nombreux exemples commentés, a été copié en kea-dhcp4.conf.bak avant d’être remplacé. Cette sauvegarde permet de revenir à l’état initial en cas d’erreur.

<p align="center"><img src="images/figure-05.png" width="750"><br><em>Figure 5 : fichier de configuration et sa sauvegarde</em></p>

### 3.2. Fichier de configuration JSON

Le contenu du fichier a ensuite été remplacé par la configuration du TP. Elle définit :

- l’interface d’écoute enp0s3, reliée au réseau interne ;
- un socket de contrôle Unix (/run/kea/kea4-ctrl-socket), utilisé plus tard par l’API REST ;
- le stockage des baux dans un fichier CSV persistant (memfile) dans un premier temps ;
- le greffon libdhcp_lease_cmds.so, nécessaire aux commandes de gestion des baux ;
- les temporisations du bail (3600 s, renouvellement à 900 s, rebind à 1800 s) et le mode authoritative ;
- le sous-réseau 192.168.10.0/24 avec sa plage et ses options (passerelle, DNS, nom de domaine) ;
- une réservation par adresse MAC pour Client 2.

```json
{
"Dhcp4": {
  "interfaces-config": { "interfaces": [ "enp0s3" ] },
  "control-socket": { "socket-type": "unix", "socket-name": "/run/kea/kea4-ctrl-socket" },
  "lease-database": { "type": "memfile", "persist": true, "name": "/var/lib/kea/kea-leases4.csv" },
  "hooks-libraries": [ { "library": "/usr/lib/x86_64-linux-gnu/kea/hooks/libdhcp_lease_cmds.so" } ],
  "valid-lifetime": 3600,
  "renew-timer": 900,
  "rebind-timer": 1800,
  "authoritative": true,
  "subnet4": [ {
    "id": 1,
    "subnet": "192.168.10.0/24",
    "pools": [ { "pool": "192.168.10.100 - 192.168.10.200" } ],
    "option-data": [
      { "name": "routers", "data": "192.168.10.1" },
      { "name": "domain-name-servers", "data": "1.1.1.1, 8.8.8.8" },
      { "name": "domain-name", "data": "lab.local" }
    ],
    "reservations": [
      { "hw-address": "08:00:27:c1:8a:75", "ip-address": "192.168.10.50", "hostname": "client2" }
    ]
  } ],
  "loggers": [ { "name": "kea-dhcp4", "output-options": [ { "output": "stdout" } ], "severity": "INFO" } ]
}
}
```

<p align="center"><img src="images/figure-06.png" width="750"><br><em>Figure 6 : contenu de /etc/kea/kea-dhcp4.conf</em></p>

### 3.3. Réservation d’adresse par adresse MAC

La section reservations du sous-réseau associe l’adresse MAC 08:00:27:c1:8a:75 (Client 2) à l’adresse 192.168.10.50 et au nom d’hôte client2. Contrairement à une adresse statique configurée sur le poste, l’adresse reste administrée par le serveur DHCP. L’adresse réservée est volontairement choisie en dehors de la plage dynamique pour ne jamais être attribuée à un autre poste.

### 3.4. Validation de la syntaxe et redémarrage

Avant de redémarrer le service, la syntaxe a été vérifiée avec l’option -t de kea-dhcp4. Sous Ubuntu 26.04, la commande lancée avec sudo échoue avec le message « Unable to open file » : le répertoire /etc/kea appartient à l’utilisateur _kea (droits 750) et le profil AppArmor de Kea interdit à root de contourner ces droits. Le test a donc été lancé sous l’identité _kea, comme le fait le service. Il se termine avec le code retour 0 et confirme que le sous-réseau 192.168.10.0/24 est chargé et que l’interface enp0s3 est utilisée.

```bash
sudo -u _kea kea-dhcp4 -t /etc/kea/kea-dhcp4.conf
echo "Code retour : $?"
sudo systemctl restart kea-dhcp4-server
```

<p align="center"><img src="images/figure-07.png" width="750"><br><em>Figure 7 : validation de la configuration (code retour 0)</em></p>

Le service a ensuite été redémarré. Il est actif et le journal affiche le message DHCP4_STARTED.

<p align="center"><img src="images/figure-08.png" width="750"><br><em>Figure 8 : service kea-dhcp4-server actif après redémarrage</em></p>

## 4. Tests depuis les postes clients

### 4.1. Obtention d’une adresse par Client 1

Une capture des ports UDP 67 et 68 a été lancée sur le serveur avec tshark. Sur Client 1, l’adresse existante a été retirée puis une nouvelle demande a été envoyée avec udhcpc. Le client obtient l’adresse 192.168.10.100, première adresse de la plage, avec un bail de 3600 secondes. La table de routage contient la passerelle 192.168.10.1 et le fichier resolv.conf reprend le domaine lab.local et les serveurs DNS 1.1.1.1 et 8.8.8.8.

<p align="center"><img src="images/figure-09.png" width="600"><br><em>Figure 9 : Client 1 reçoit 192.168.10.100 et les options du serveur</em></p>

### 4.2. Observation du cycle DORA

L’analyse de la capture avec tshark (filtre d’affichage dhcp, nouveau nom du filtre bootp des anciennes versions de Wireshark) montre les quatre messages du cycle DORA, tous liés par le même identifiant de transaction 0x64588f4e :

- Discover : le client, qui n’a pas encore d’adresse (0.0.0.0), diffuse une recherche de serveur vers 255.255.255.255 ;
- Offer : le serveur 192.168.10.1 propose l’adresse 192.168.10.100 avec le masque, la passerelle, les DNS et la durée du bail ;
- Request : le client diffuse sa demande officielle de l’adresse proposée ;
- ACK : le serveur confirme l’attribution, le bail de 3600 secondes commence.

```bash
# sur le serveur
sudo tshark -i enp0s3 -f "port 67 or port 68" -w /tmp/dora.pcapng
# sur le client
sudo udhcpc -i eth0 -n -q -x hostname:client1
# analyse
tshark -r /tmp/dora.pcapng -Y dhcp
```

<p align="center"><img src="images/figure-10.png" width="750"><br><em>Figure 10 : cycle DORA capturé avec tshark</em></p>

### 4.3. Journalisation et fichier des baux

Le journal du service enregistre chaque étape (DHCPDISCOVER reçu, bail proposé, DHCPREQUEST reçu, bail alloué). Le fichier /var/lib/kea/kea-leases4.csv conserve l’adresse, l’adresse MAC, la durée, l’expiration et le nom d’hôte de chaque bail attribué.

<p align="center"><img src="images/figure-11.png" width="750"><br><em>Figure 11 : journal de Kea et fichier des baux memfile</em></p>

### 4.4. Vérification de la réservation (Client 2)

Trois demandes d’adresse successives ont été faites depuis Client 2, en retirant l’adresse avant chacune d’elles. À chaque fois, le client reçoit l’adresse réservée 192.168.10.50 et non une adresse de la plage dynamique.

<p align="center"><img src="images/figure-12.png" width="600"><br><em>Figure 12 : Client 2 reçoit toujours 192.168.10.50</em></p>

Côté serveur, la capture montre quatre cycles DORA complets pour l’adresse MAC 08:00:27:c1:8a:75 (le démarrage du poste puis les trois demandes) et le journal contient un message DHCP4_LEASE_ALLOC pour 192.168.10.50 à chaque cycle.

<p align="center"><img src="images/figure-13.png" width="750"><br><em>Figure 13 : cycles DORA et allocations de 192.168.10.50 côté serveur</em></p>

## 5. Bascule vers le backend MySQL

### 5.1. Création de la base de données

Une session d’administration MySQL a été ouverte pour créer la base kea et l’utilisateur kea, puis lui donner tous les droits sur cette base. La variable log_bin_trust_function_creators a été activée afin de permettre la création des fonctions et déclencheurs du schéma de Kea.

```sql
CREATE DATABASE kea;
CREATE USER 'kea'@'localhost' IDENTIFIED BY '********';
GRANT ALL PRIVILEGES ON kea.* TO 'kea'@'localhost';
SET GLOBAL log_bin_trust_function_creators = 1;
```

<p align="center"><img src="images/figure-14.png" width="750"><br><em>Figure 14 : création de la base et de l’utilisateur kea</em></p>

### 5.2. Initialisation du schéma avec kea-admin

L’utilitaire kea-admin db-init crée les tables de Kea dans la base à partir du script dhcpdb_create.mysql. La version du schéma obtenue est 30.0.

```bash
sudo kea-admin db-init mysql -u kea -p ******** -n kea
```

<p align="center"><img src="images/figure-15.png" width="750"><br><em>Figure 15 : initialisation de la base avec kea-admin</em></p>

### 5.3. Modification de la configuration

Dans kea-dhcp4.conf, le bloc lease-database de type memfile a été remplacé par un bloc de type mysql (base kea, utilisateur kea, hôte localhost, port 3306). Un bloc hosts-database identique a été ajouté pour que les réservations puissent aussi être enregistrées dans la base. Avec Kea 3.0, il faut en plus charger le greffon libdhcp_mysql.so, et le greffon libdhcp_host_cmds.so a été ajouté pour gérer les réservations par l’API.

```json
"lease-database": { "type": "mysql", "name": "kea", "user": "kea", "password": "********", "host": "localhost", "port": 3306 },
"hosts-database": { "type": "mysql", "name": "kea", "user": "kea", "password": "********", "host": "localhost", "port": 3306 },
"hooks-libraries": [
  { "library": "/usr/lib/x86_64-linux-gnu/kea/hooks/libdhcp_mysql.so" },
  { "library": "/usr/lib/x86_64-linux-gnu/kea/hooks/libdhcp_lease_cmds.so" },
  { "library": "/usr/lib/x86_64-linux-gnu/kea/hooks/libdhcp_host_cmds.so" }
],
```

<p align="center"><img src="images/figure-16.png" width="750"><br><em>Figure 16 : configuration avec le backend MySQL</em></p>

### 5.4. Redémarrage et vérification du backend

Après un nouveau test de syntaxe et un redémarrage, le journal confirme le chargement des greffons et l’ouverture de la base des baux (MYSQL_LB_DB) et de la base des réservations (MYSQL_HB_DB) sur localhost.

<p align="center"><img src="images/figure-17.png" width="750"><br><em>Figure 17 : Kea utilise maintenant MySQL</em></p>

### 5.5. Baux enregistrés dans MySQL

Les deux clients ont renouvelé leur adresse. Client 1 obtient de nouveau 192.168.10.100 et Client 2 obtient toujours 192.168.10.50.

<p align="center"><img src="images/figure-18.png" width="600"><br><em>Figure 18 : renouvellement de Client 1</em></p>

<p align="center"><img src="images/figure-19.png" width="600"><br><em>Figure 19 : renouvellement de Client 2</em></p>

La table kea.lease4 contient bien les deux baux, avec l’adresse IP, l’adresse MAC, le nom d’hôte, la durée de validité et la date d’expiration.

<p align="center"><img src="images/figure-20.png" width="750"><br><em>Figure 20 : baux stockés dans la table kea.lease4</em></p>

## 6. Pilotage par l’API REST

### 6.1. Activation du Control Agent

Après installation, le service kea-ctrl-agent n’était pas démarré. Sa configuration impose une authentification HTTP Basic pour l’utilisateur kea-api et le service ne démarre que si le fichier de mot de passe /etc/kea/kea-api-password existe et n’est pas vide.

<p align="center"><img src="images/figure-21.png" width="750"><br><em>Figure 21 : configuration du Control Agent et condition de démarrage non remplie</em></p>

Le fichier de mot de passe a été créé (propriétaire root:_kea, droits 640) puis le service a été redémarré. Il écoute sur 127.0.0.1, port 8000. Le journal précise que le Control Agent est déprécié dans Kea 3.0 : ses fonctions sont progressivement reprises directement par les serveurs DHCP.

<p align="center"><img src="images/figure-22.png" width="750"><br><em>Figure 22 : Control Agent actif sur le port 8000</em></p>

### 6.2. Interrogation des baux actifs (lease4-get-all)

La commande lease4-get-all, envoyée en JSON par une requête HTTP POST avec curl, renvoie le code résultat 0 et « 2 IPv4 lease(s) found ». On y retrouve le bail de Client 2 (192.168.10.50, adresse MAC réservée) et celui de Client 1 (192.168.10.100). Ces baux proviennent de la base MySQL, ce qui prouve que le backend a bien basculé.

```bash
curl -s -u kea-api:******** -X POST -H "Content-Type: application/json" \
  -d '{ "command": "lease4-get-all", "service": ["dhcp4"] }' \
  http://127.0.0.1:8000 | jq
```

<p align="center"><img src="images/figure-23.png" width="750"><br><em>Figure 23 : baux actifs renvoyés par l’API REST</em></p>

### 6.3. Récupération de la configuration active (config-get)

La commande config-get renvoie la configuration réellement chargée par le serveur. Elle confirme que lease-database et hosts-databases sont de type mysql, ainsi que le sous-réseau et la plage configurés.

<p align="center"><img src="images/figure-24.png" width="750"><br><em>Figure 24 : configuration active renvoyée par config-get</em></p>

### 6.4. Ajout d’une réservation à chaud

La commande reservation-add ajoute, sans redémarrer le service, une réservation de l’adresse 192.168.10.60 pour l’adresse MAC 08:00:27:11:22:33. Le serveur répond « Host added. » et la réservation apparaît immédiatement dans la table kea.hosts de MySQL.

```bash
curl -s -u kea-api:******** -X POST -H "Content-Type: application/json" -d '{
  "command": "reservation-add", "service": ["dhcp4"],
  "arguments": { "reservation": { "subnet-id": 1,
    "hw-address": "08:00:27:11:22:33", "ip-address": "192.168.10.60" } } }' \
  http://127.0.0.1:8000 | jq
```

<p align="center"><img src="images/figure-25.png" width="750"><br><em>Figure 25 : réservation ajoutée par l’API et visible dans MySQL</em></p>

## 7. Difficultés rencontrées et solutions

- Horloge de la machine virtuelle en retard d’un jour : apt refusait les dépôts. Solution : remise à l’heure du système avant la mise à jour.
- Kea 3.0.3 au lieu de 2.4 : le support MySQL n’est plus intégré au binaire. Solution : chargement du greffon libdhcp_mysql.so dans hooks-libraries.
- AppArmor et droits de /etc/kea : sudo kea-dhcp4 -t ne pouvait pas lire le fichier. Solution : lancer le test avec sudo -u _kea.
- Control Agent inactif : fichier de mot de passe de l’API absent. Solution : création de /etc/kea/kea-api-password et utilisation de l’authentification Basic avec curl.
- Mémoire insuffisante sur l’hôte pour trois bureaux Ubuntu : les sessions live se figeaient. Solution : clients démarrés sur Tiny Core Linux.

## 8. Bilan des vérifications

| Manipulation demandée | Résultat obtenu |
|---|---|
| Installer kea-dhcp4-server, configurer un subnet, un pool et une réservation MAC | Réalisé : Kea 3.0.3, subnet 192.168.10.0/24, pool .100 à .200, réservation de Client 2 |
| Valider la syntaxe puis redémarrer le service | Réalisé : kea-dhcp4 -t renvoie 0, service actif |
| Observer le cycle DORA avec Wireshark | Réalisé avec tshark : Discover, Offer, Request, ACK |
| Vérifier que le poste réservé reçoit toujours la même adresse | Réalisé : 192.168.10.50 à chaque demande et après la bascule MySQL |
| Basculer vers MySQL et interroger les baux par l’API REST | Réalisé : lease4-get-all renvoie les 2 baux depuis MySQL |

## Conclusion

Ce travail pratique nous a permis de déployer un serveur DHCP moderne avec Kea. La configuration au format JSON, validée avant chaque redémarrage, a permis de distribuer automatiquement adresses, passerelle et serveurs DNS aux postes clients. L’observation du cycle DORA avec tshark a montré concrètement les quatre échanges entre le client et le serveur, et la réservation par adresse MAC a garanti que le poste réservé reçoit toujours la même adresse.

La bascule vers MySQL a montré l’intérêt d’un backend de base de données pour centraliser les baux, condition nécessaire à la haute disponibilité. Enfin, l’API REST a permis de consulter les baux, de lire la configuration active et d’ajouter une réservation sans redémarrer le service. Le TP a également mis en évidence les évolutions de Kea 3.0 par rapport au cours (greffon MySQL séparé, Control Agent déprécié) ainsi que les protections apportées par AppArmor sous Ubuntu 26.04.
