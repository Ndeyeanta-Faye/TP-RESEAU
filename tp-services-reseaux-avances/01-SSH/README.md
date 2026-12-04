# TP 1 : Mise en place du protocole SSH

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique  
Licence 3 GLSI-C, année universitaire 2026-2027  
Module : Services Réseaux Avancés, Dr. Kéba GUEYE  
Réalisé par : Ndèye Anta FAYE et Aïcha DIOUF

Version PDF du rapport : [Rapport_TP_SSH_Ndeye_Anta_FAYE.pdf](Rapport_TP_SSH_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [1. Introduction](#1-introduction)
- [2. Environnement de travail](#2-environnement-de-travail)
- [3. Étape 1 : Installation du serveur SSH](#3-étape-1-installation-du-serveur-ssh)
- [4. Étape 2 : Connexion SSH depuis le client](#4-étape-2-connexion-ssh-depuis-le-client)
- [5. Étape 3 : Configuration des clés SSH](#5-étape-3-configuration-des-clés-ssh)
  - [5.1 Génération de la paire de clés](#51-génération-de-la-paire-de-clés)
  - [5.2 Copie de la clé publique avec scp](#52-copie-de-la-clé-publique-avec-scp)
  - [5.3 Autorisation de la clé sur le serveur](#53-autorisation-de-la-clé-sur-le-serveur)
  - [5.4 Test de la connexion par clé](#54-test-de-la-connexion-par-clé)
- [6. Étape 4 : Tunnels SSH](#6-étape-4-tunnels-ssh)
  - [6.1 Tunnel vers le serveur web (Apache)](#61-tunnel-vers-le-serveur-web-apache)
  - [6.2 Tunnel vers la base de données](#62-tunnel-vers-la-base-de-données)
- [7. Remarques de sécurité](#7-remarques-de-sécurité)
- [8. Conclusion](#8-conclusion)

## 1. Introduction

SSH (Secure Shell) est un protocole qui permet d'ouvrir une session à distance sur une machine, de transférer des fichiers et de faire passer d'autres protocoles dans un canal chiffré. Il utilise par défaut le port TCP 22. Ce TP comporte quatre étapes : installer un serveur SSH, s'y connecter depuis un client, configurer l'authentification par clés et créer des tunnels SSH.

## 2. Environnement de travail

- Serveur : machine virtuelle Ubuntu 26.10 sous VirtualBox (nom d’hôte aicha-diouf- VirtualBox), adresse 10.163.36.228.

- Client : PC Windows (adresse 10.163.36.133), qui utilise le client OpenSSH intégré à PowerShell.

Les deux machines sont sur le même réseau local. Un ping dans chaque sens confirme qu’elles communiquent.

<p align="center"><img src="images/figure-01.png" width="700"></p>

<p align="center"><em>Figure 1 : Ping de la machine virtuelle vers le poste Windows (10.163.36.133)</em></p>

<p align="center"><img src="images/figure-02.jpeg" width="700"></p>

<p align="center"><em>Figure 2 : Ping du poste Windows vers la machine virtuelle (4 paquets reçus, 0 % de perte)</em></p>

## 3. Étape 1 : Installation du serveur SSH

Sur la machine virtuelle, nous avons installé le paquet openssh-server (déjà présent dans sa dernière version), puis activé le service au démarrage et vérifié son état.

```bash
sudo apt update
sudo apt install openssh-server
sudo systemctl enable ssh
sudo systemctl start ssh
sudo systemctl status ssh
sudo ss -tlnp | grep :22
```

Le service est « enabled » et « active (running) ». La commande ss montre que sshd écoute sur le port 22 en IPv4 (0.0.0.0:22) et en IPv6 ([::]:22) : le serveur est opérationnel.

<p align="center"><img src="images/figure-03.png" width="700"></p>

<p align="center"><em>Figure 3 : Installation, état du service ssh et port 22 en écoute</em></p>

## 4. Étape 2 : Connexion SSH depuis le client

Depuis PowerShell sur le poste Windows, nous avons d’abord testé l’accès au port 22 avec

```bash
Test-NetConnection (TcpTestSucceeded : True), puis ouvert une session avec la syntaxe ssh
```

utilisateur@adresse_ip.

```bash
Test-NetConnection 10.163.36.228 -Port 22
ssh aicha-diouf@10.163.36.228
```

À la première connexion, le client indique que l’authenticité de l’hôte ne peut pas être établie car sa clé ED25519 est inconnue. Après confirmation par « yes », l’empreinte est enregistrée dans le fichier known_hosts : lors des connexions suivantes, le client la comparera à celle reçue pour détecter une usurpation du serveur. Le premier mot de passe saisi a été refusé (Permission denied), le second a été accepté et la session s’est ouverte.

<p align="center"><img src="images/figure-04.jpeg" width="700"></p>

<p align="center"><em>Figure 4 : Test du port 22 et première connexion SSH depuis Windows</em></p>

## 5. Étape 3 : Configuration des clés SSH

L’authentification par clés remplace le mot de passe par une paire de clés : la clé privée reste secrète sur la machine de l’utilisateur, la clé publique est copiée sur la machine à laquelle on veut se connecter.

### 5.1 Génération de la paire de clés

Sur le poste Windows, nous avons généré une paire de clés ED25519, en acceptant l’emplacement par défaut. Les fichiers id_ed25519 (clé privée, à ne jamais partager) et id_ed25519.pub (clé publique) sont créés dans le dossier .ssh.

```bash
ssh-keygen -t ed25519
```

<p align="center"><img src="images/figure-05.jpeg" width="700"></p>

<p align="center"><em>Figure 5 : Génération de la paire de clés ED25519 sur Windows</em></p>

### 5.2 Copie de la clé publique avec scp

La commande scp copie un fichier à travers SSH. Ici, elle récupère le fichier id_ed25519.pub depuis le dossier .ssh de la machine virtuelle ; le fichier est bien présent sur le poste Windows (116 octets).

```bash
scp aicha-diouf@10.163.36.228:/home/aicha-diouf/.ssh/id_ed25519.pub .
```

<p align="center"><img src="images/figure-06.jpeg" width="700"></p>

<p align="center"><em>Figure 6 : Transfert d’une clé publique avec scp et vérification avec dir</em></p>

### 5.3 Autorisation de la clé sur le serveur

Pour que le serveur accepte une clé, son contenu doit être ajouté au fichier ~/.ssh/authorized_keys du compte visé. Sur la machine virtuelle, nous avons listé le dossier .ssh puis ajouté la clé publique à ce fichier.

```bash
ls
cat ~/id_ed25519.pub >> ~/.ssh/authorized_keys
```

<p align="center"><img src="images/figure-07.png" width="700"></p>

<p align="center"><em>Figure 7 : Ajout de la clé publique au fichier authorized_keys</em></p>

### 5.4 Test de la connexion par clé

De retour sur le poste Windows, la commande ssh ouvre la session directement, sans demande de mot de passe. L’affichage du fichier authorized_keys sur le serveur montre la clé du client (fayen@DESKTOP-GIHEQUD) parmi les clés autorisées.

```bash
ssh aicha-diouf@10.163.36.228
cat ~/.ssh/authorized_keys
```

<p align="center"><img src="images/figure-08.jpeg" width="700"></p>

<p align="center"><em>Figure 8 : Connexion sans mot de passe et contenu de authorized_keys</em></p>

## 6. Étape 4 : Tunnels SSH

Un tunnel SSH fait passer le trafic d’un autre protocole (HTTP, MySQL…) à l’intérieur d’une connexion SSH chiffrée. Nous utilisons la redirection de port locale :

```bash
ssh -L port_local:hôte_distant:port_distant utilisateur@serveur
```

### 6.1 Tunnel vers le serveur web (Apache)

Le serveur web Apache écoute sur le port 80 de la machine virtuelle. Le tunnel redirige le port 1024 du client vers ce port 80 :

```bash
ssh -L 1024:127.0.0.1:80 aicha-diouf@10.163.36.228
```

Tant que la session SSH reste ouverte, l’adresse http://localhost:1024 affiche dans le navigateur la page par défaut d’Apache2 du serveur distant (« It works! »).

<p align="center"><img src="images/figure-09.jpeg" width="700"></p>

<p align="center"><em>Figure 9 : Page Apache2 du serveur affichée à travers le tunnel (http://localhost:1024)</em></p>

### 6.2 Tunnel vers la base de données

De la même façon, le port local 3307 est redirigé vers le port 3306 du serveur, où écoute la base de données. Le port 3307 est choisi car le 3306 peut déjà être occupé en local.

```bash
ssh -L 3307:127.0.0.1:3306 aicha-diouf@10.163.36.228
```

Sur le client Windows, Test-NetConnection 127.0.0.1 -Port 3307 renvoie TcpTestSucceeded : True : le port local est bien ouvert et relié au serveur par le tunnel.

<p align="center"><img src="images/figure-10.jpeg" width="700"></p>

<p align="center"><em>Figure 10 : Tunnel vers le port 3306 du serveur et test du port local 3307</em></p>

## 7. Remarques de sécurité

- Une clé privée ne doit jamais être partagée ; seule la clé publique circule.

- Protéger la clé privée par une phrase secrète est recommandé en pratique.

- Une fois l’authentification par clé validée, on peut désactiver les mots de passe dans /etc/ssh/sshd_config (PasswordAuthentication no).

## 8. Conclusion

Ce TP nous a permis d’installer et de vérifier un serveur OpenSSH, de nous y connecter depuis un client Windows, de mettre en place l’authentification par clé publique et d’utiliser des tunnels SSH pour atteindre un serveur web et une base de données à travers un canal chiffré.
