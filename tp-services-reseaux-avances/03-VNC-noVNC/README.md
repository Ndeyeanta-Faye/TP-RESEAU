# TP 3 : Configuration et utilisation de VNC et noVNC

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique  
Licence 3 GLSI-C, année universitaire 2026-2027  
Module : Services Réseaux Avancés, Dr. Kéba GUEYE  
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_VNC_noVNC_Ndeye_Anta_FAYE.pdf](Rapport_TP_VNC_noVNC_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Installation et configuration de VNC](#1-installation-et-configuration-de-vnc)
  - [1.1. Mise à jour du système](#11-mise-à-jour-du-système)
  - [1.2. Installation de TigerVNC](#12-installation-de-tigervnc)
  - [1.3. Installation de l’environnement XFCE](#13-installation-de-lenvironnement-xfce)
  - [1.4. Initialisation de la session VNC](#14-initialisation-de-la-session-vnc)
  - [1.5. Configuration du démarrage de XFCE](#15-configuration-du-démarrage-de-xfce)
  - [1.6. Redémarrage du serveur VNC](#16-redémarrage-du-serveur-vnc)
  - [1.7. Vérification de l’accès VNC](#17-vérification-de-laccès-vnc)
- [2. Installation et configuration de noVNC](#2-installation-et-configuration-de-novnc)
  - [2.1. Récupération du dépôt noVNC](#21-récupération-du-dépôt-novnc)
  - [2.2. Installation de Websockify](#22-installation-de-websockify)
  - [2.3. Préparation de la session VNC](#23-préparation-de-la-session-vnc)
  - [2.4. Lancement du service noVNC](#24-lancement-du-service-novnc)
  - [2.5. Accès depuis le navigateur](#25-accès-depuis-le-navigateur)
- [3. Sécurisation avec un tunnel SSH](#3-sécurisation-avec-un-tunnel-ssh)
- [4. Tests et vérifications](#4-tests-et-vérifications)
  - [4.1. Test de connexion](#41-test-de-connexion)
  - [4.2. Vérification de la stabilité](#42-vérification-de-la-stabilité)
- [5. Questions de réflexion](#5-questions-de-réflexion)
  - [5.1. Quelle est l’utilité de Websockify dans l’architecture de noVNC ?](#51-quelle-est-lutilité-de-websockify-dans-larchitecture-de-novnc)
  - [5.2. Quelles sont les différences entre noVNC et les autres clients VNC standards ?](#52-quelles-sont-les-différences-entre-novnc-et-les-autres-clients-vnc-standards)
  - [5.3. Quels sont les avantages et les inconvénients de noVNC par rapport à une application VNC native ?](#53-quels-sont-les-avantages-et-les-inconvénients-de-novnc-par-rapport-à-une-application-vnc-native)
  - [Avantages](#avantages)
  - [Inconvénients](#inconvénients)
- [Conclusion](#conclusion)

## Introduction

L’administration à distance occupe une place importante dans la gestion des systèmes informatiques. Elle permet à un utilisateur ou à un administrateur d’accéder à une machine et de la contrôler sans être physiquement présent devant celle-ci.

Ce travail pratique porte sur la configuration et l’utilisation de VNC et de noVNC sous Linux. VNC permet de partager et de contrôler un environnement graphique à distance. noVNC rend cet accès possible depuis un navigateur Web, sans imposer l’installation d’un logiciel client VNC sur le poste utilisé.Le travail consiste à préparer un serveur VNC, à configurer l’environnement graphique, à installer noVNC et son composant de communication Websockify, puis à tester l’accès distant. Le TP aborde également la sécurisation de la connexion au moyen d’un tunnel SSH.

## 1. Installation et configuration de VNC

### 1.1. Mise à jour du système

La première opération consiste à actualiser la liste des paquets disponibles et à installer les mises à jour du système. Cette préparation permet de réduire les problèmes liés à des paquets obsolètes avant l’installation des outils.

### 1.2. Installation de TigerVNC

TigerVNC est le serveur utilisé pour rendre possible le contrôle graphique à distance. Son installation prépare la machine Ubuntu à accepter des connexions VNC.

<p align="center"><img src="images/figure-01.jpeg" width="700"></p>

### 1.3. Installation de l’environnement XFCE

XFCE est un environnement de bureau léger. Il fournit l’interface graphique qui sera affichée lors de la connexion distante. Son utilisation est adaptée à une session VNC car il limite la consommation de ressources par rapport à certains environnements plus lourds.

<p align="center"><img src="images/figure-02.jpeg" width="700"></p>

### 1.4. Initialisation de la session VNC

Une première session VNC est créée afin de générer la configuration initiale et de définir le mot de passe d’accès. Dans la configuration du TP, la session numéro 1 correspond généralement au port 5901, mais celle ci étant déjà occupé j’ai utilisé la session 2 et port 5902.

### 1.5. Configuration du démarrage de XFCE

Le fichier de démarrage de VNC est configuré pour lancer l’environnement XFCE lors de l’ouverture d’une session distante. Il est ensuite rendu exécutable afin que le serveur puisse l’utiliser. Cette étape permet d’associer la session VNC à un bureau graphique utilisable.

### 1.6. Redémarrage du serveur VNC

Après la configuration du fichier de démarrage, la session VNC est arrêtée puis relancée afin que les modifications soient prises en compte.

<p align="center"><img src="images/figure-03.jpeg" width="700"></p>

### 1.7. Vérification de l’accès VNC

Une connexion est effectuée à partir d’un client VNC en indiquant l’adresse IP du serveur et le port correspondant à la session. Le mot de passe défini lors de l’initialisation est utilisé pour accéder au bureau distant

<p align="center"><img src="images/figure-04.jpeg" width="700"></p>

## 2. Installation et configuration de noVNC

### 2.1. Récupération du dépôt noVNC

Git est utilisé pour récupérer le dépôt officiel de noVNC. Les fichiers du projet sont placés dans le répertoire choisi sur le serveur, puis l’utilisateur se positionne dans le dossier noVNC pour poursuivre la configuration.

### 2.2. Installation de Websockify

Websockify est le composant qui assure le relais entre les WebSockets utilisés par le navigateur et le serveur VNC. Le navigateur ne communique donc pas directement avec le serveur VNC selon le même mécanisme qu’un client VNC classique : Websockify assure l’adaptation et le transfert des échanges.

### 2.3. Préparation de la session VNC

La session VNC est initialisée et le fichier de démarrage est vérifié afin que l’environnement XFCE soit lancé correctement. La session est ensuite redémarrée pour appliquer la configuration.

<p align="center"><img src="images/figure-05.jpeg" width="700"></p>

<p align="center"><img src="images/figure-06.png" width="700"></p>

### 2.4. Lancement du service noVNC

Le service noVNC est lancé depuis son répertoire d’installation. Il est configuré pour se connecter au serveur VNC local sur le port 5902. Le service Web noVNC est généralement accessible sur le port 6080.

<p align="center"><img src="images/figure-07.jpeg" width="700"></p>

### 2.5. Accès depuis le navigateur

Une fois le service lancé, l’adresse Web du serveur est saisie dans le navigateur. L’interface noVNC apparaît et permet de demander une connexion à la session VNC. Après authentification, le bureau Ubuntu distant s’affiche dans la fenêtre du navigateur.

<p align="center"><img src="images/figure-08.jpeg" width="700"></p>

<p align="center"><img src="images/figure-09.jpeg" width="700"></p>

## 3. Sécurisation avec un tunnel SSH

Le TP présente la possibilité de sécuriser l’accès en établissant un tunnel SSH entre la machine cliente et le serveur. Le tunnel chiffre les échanges qui transitent entre les deux machines et redirige le port local du client vers le service noVNC du serveur. Une fois le tunnel établi, l’accès au service se fait depuis l’adresse locale du client.

Cette étape est indiquée comme facultative dans le document du TP. Elle doit être présentée comme réalisée uniquement si le tunnel a effectivement été créé et testé.

<p align="center"><img src="images/figure-10.jpeg" width="700"></p>

## 4. Tests et vérifications

### 4.1. Test de connexion

Le premier test consiste à accéder à noVNC depuis un navigateur, à établir la connexion avec le mot de passe VNC et à vérifier que le bureau distant apparaît. L’ouverture d’une application graphique permet également de confirmer que les interactions avec la session distante fonctionnent.

<p align="center"><img src="images/figure-09.jpeg" width="700"></p>

### 4.2. Vérification de la stabilité

Le document du TP demande également de redémarrer la machine afin d’observer si les services VNC et noVNC démarrent automatiquement. Ce test permet de distinguer le bon fonctionnement d’une session lancée manuellement de la disponibilité automatique des services après redémarrage. Si le démarrage automatique n’a pas été configuré ou vérifié, il ne faut pas le déclarer comme validé.

<p align="center"><img src="images/figure-11.jpeg" width="700"></p>

## 5. Questions de réflexion

### 5.1. Quelle est l’utilité de Websockify dans l’architecture de noVNC ?

Websockify sert d’intermédiaire entre le navigateur Web et le serveur VNC. Le navigateur utilise les WebSockets pour communiquer avec noVNC, tandis que le serveur VNC utilise le protocole VNC/RFB. Websockify relaie les échanges entre ces deux côtés et permet ainsi au navigateur de communiquer avec le serveur VNC. Il joue donc un rôle essentiel dans l’architecture de noVNC.

### 5.2. Quelles sont les différences entre noVNC et les autres clients VNC standards ?

Les clients VNC standards sont généralement des applications qu’il faut installer sur l’ordinateur client, par exemple un logiciel de visualisation VNC. noVNC, au contraire, fonctionne dans un navigateur Web compatible. Il permet donc d’accéder à une session VNC sans installer un client VNC natif sur le poste utilisé. Dans son architecture, noVNC s’appuie également sur WebSockets et Websockify pour assurer la communication avec le serveur VNC.

### 5.3. Quels sont les avantages et les inconvénients de noVNC par rapport à une application VNC native ?

### Avantages

- Accès depuis un navigateur Web, sans installation d’un client VNC dédié.

- Utilisation possible depuis différents systèmes disposant d’un navigateur compatible.

- Accès pratique depuis plusieurs types d’appareils.

- Centralisation de l’accès distant au moyen d’une interface Web.

### Inconvénients

- Dépendance à la disponibilité et à la compatibilité du navigateur Web.

- Nécessité de configurer noVNC et Websockify sur le serveur.

- La fluidité dépend notamment de la qualité du réseau et des ressources disponibles.

- Une configuration de sécurité adaptée reste nécessaire pour protéger les communications et l’accès au bureau distant.

Ainsi, noVNC est particulièrement intéressant lorsque l’on souhaite faciliter l’accès à distance sans installer de logiciel client. Une application VNC native peut toutefois être préférable dans certains contextes où l’on recherche des fonctions propres à un client ou une intégration particulière.

## Conclusion

Ce travail pratique nous a permis d’étudier et de mettre en œuvre une solution de contrôle à distance d’une machine Linux à l’aide de VNC et de noVNC. La configuration de TigerVNC et de l’environnement XFCE permet de rendre disponible une session graphique distante. L’installation de noVNC et de Websockify permet ensuite d’accéder à cette session depuis un navigateur Web.

Les tests de connexion permettent de vérifier l’accès au bureau distant et l’utilisation des applications graphiques. Le TP met également en évidence l’importance de la sécurisation des communications, notamment au moyen d’un tunnel SSH. Cette manipulation nous a ainsi permis de mieux comprendre les principes de l’administration à distance, le rôle des différents composants et l’intérêt d’une solution multiplateforme accessible depuis un navigateur.
