# TP 2 : Configuration et utilisation du Remote Desktop Protocol

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique  
Licence 3 GLSI-C, année universitaire 2026-2027  
Module : Services Réseaux Avancés, Dr. Kéba GUEYE  
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_RDP_Ndeye_Anta_FAYE.pdf](Rapport_TP_RDP_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Objectifs et environnement de travail](#1-objectifs-et-environnement-de-travail)
- [2. Configuration du serveur Windows](#2-configuration-du-serveur-windows)
  - [2.1. Vérification de la compatibilité de Windows](#21-vérification-de-la-compatibilité-de-windows)
  - [2.2. Vérification de l’activation du Bureau à distance](#22-vérification-de-lactivation-du-bureau-à-distance)
  - [2.3. Vérification du service Bureau à distance](#23-vérification-du-service-bureau-à-distance)
  - [2.4. Gestion des utilisateurs autorisés](#24-gestion-des-utilisateurs-autorisés)
  - [2.5. Vérification du pare-feu Windows](#25-vérification-du-pare-feu-windows)
- [3. Tests de connectivité depuis Ubuntu](#3-tests-de-connectivité-depuis-ubuntu)
  - [3.1. Vérification de la communication IP](#31-vérification-de-la-communication-ip)
  - [3.2. Vérification du port RDP](#32-vérification-du-port-rdp)
- [4. Tentative de connexion avec Remmina](#4-tentative-de-connexion-avec-remmina)
- [5. Analyse des résultats et difficultés rencontrées](#5-analyse-des-résultats-et-difficultés-rencontrées)
- [Conclusion](#conclusion)

## Introduction

L’administration à distance permet de contrôler un ordinateur sans être physiquement devant celui- ci. Le protocole RDP, intégré aux éditions professionnelles de Windows, offre un accès au bureau d’une machine distante à travers un réseau. Il repose notamment sur le port TCP 3389 dans une configuration standard. L’objectif de ce TP est de configurer un poste Windows comme serveur RDP, puis de vérifier son accessibilité depuis un client Linux.

## 1. Objectifs et environnement de travail

Les objectifs opérationnels sont les suivants : vérifier la compatibilité du système Windows, activer le Bureau à distance, autoriser les utilisateurs concernés, contrôler le pare-feu et le service système, puis tester la connectivité depuis Ubuntu à l’aide de ping, netcat et Remmina.

L’environnement observé dans les captures comprend un ordinateur Windows 10 Professionnel version 22H2 (build 19045.6466) et une machine cliente Ubuntu exécutée dans VirtualBox. L’adresse IPv4 de la machine Ubuntu est 192.168.1.23/24 ; le serveur Windows ciblé lors des tests réseau est 192.168.1.24.

<p align="center"><img src="images/figure-01.jpeg" width="700"></p>

<p align="center"><em>Figure 1 — Vérification de l’édition Windows : Windows 10 Professionnel, version 22H2.</em></p>

<p align="center"><img src="images/figure-02.jpeg" width="700"></p>

<p align="center"><em>Figure 2 — Configuration réseau de la machine Ubuntu : adresse IPv4 192.168.1.23/24.</em></p>

## 2. Configuration du serveur Windows

### 2.1. Vérification de la compatibilité de Windows

La capture des spécifications système indique que l’ordinateur utilise Windows 10 Professionnel. Cette édition prend en charge la fonction hôte du Bureau à distance, contrairement à l’édition Windows Famille. La condition logicielle préalable au TP est donc satisfaite.

### 2.2. Vérification de l’activation du Bureau à distance

Les commandes netstat permettent d’observer les ports en écoute. La première vérification fait apparaître le port TCP 3390 en état LISTENING sur les interfaces IPv4 et IPv6. Une autre vérification fait apparaître le port TCP 3389 en écoute, ainsi que des entrées UDP associées à ce port. Ces résultats indiquent qu’un service écoute sur ces ports. Le port 3389 correspond au port RDP standard ; le port 3390 peut correspondre à une configuration distincte, notamment à un service RDP de VirtualBox.

<p align="center"><img src="images/figure-03.jpeg" width="700"></p>

<p align="center"><em>Figure 3 — Le port TCP 3390 apparaît en écoute sur les interfaces IPv4 et IPv6.</em></p>

<p align="center"><img src="images/figure-04.jpeg" width="700"></p>

<p align="center"><em>Figure 4 — Le port TCP 3389, utilisé habituellement par RDP, apparaît en écoute ; des entrées UDP sont également présentes.</em></p>

### 2.3. Vérification du service Bureau à distance

La commande sc query termservice retourne l’état RUNNING pour le service TermService. Cela confirme que le service Windows associé aux services Bureau à distance est démarré au moment de la vérification.

<p align="center"><img src="images/figure-05.jpeg" width="700"></p>

<p align="center"><em>Figure 5 — État du service TermService : RUNNING.</em></p>

### 2.4. Gestion des utilisateurs autorisés

La commande net localgroup permet d’afficher les membres du groupe local « Utilisateurs du Bureau à distance ». La capture montre le compte tprdp parmi les membres du groupe. Un autre écran montre la création du compte tprdp avec net user. Les informations d’identification ont été masquées dans le présent rapport afin de ne pas divulguer de mot de passe.

<p align="center"><img src="images/figure-06.jpeg" width="700"></p>

<p align="center"><em>Figure 6 — Consultation du groupe local « Utilisateurs du Bureau à distance » et de ses membres.</em></p>

<p align="center"><img src="images/figure-07.jpeg" width="700"></p>

<p align="center"><em>Figure 7 — Création d’un compte utilisateur local destiné aux essais RDP</em></p>

Une capture supplémentaire montre une tentative de modification du compte fayen qui se termine par « Erreur système 5 — Accès refusé ». Ce résultat signifie que la commande a été exécutée sans les privilèges suffisants. Pour modifier un compte local, il faut ouvrir l’invite de commandes en tant qu’administrateur.

<p align="center"><img src="images/figure-08.jpeg" width="700"></p>

<p align="center"><em>Figure 8 — Échec d’une modification de compte en raison d’un accès refusé</em></p>

### 2.5. Vérification du pare-feu Windows

La capture des paramètres du pare-feu montre que la règle « Bureau à distance » est cochée pour le profil Privé, tandis que le profil Public n’est pas activé sur cette ligne. Ce réglage limite l’autorisation au réseau privé, ce qui est cohérent avec un essai effectué sur un réseau local de confiance. Les règles entrantes TCP et UDP liées au Bureau à distance doivent également être actives.

<p align="center"><img src="images/figure-09.jpeg" width="700"></p>

<p align="center"><em>Figure 9 — Autorisation du Bureau à distance pour le profil réseau Privé.</em></p>

## 3. Tests de connectivité depuis Ubuntu

### 3.1. Vérification de la communication IP

Depuis le terminal Ubuntu, la commande ping -c 4 192.168.1.24 est exécutée. Les quatre paquets envoyés reçoivent une réponse, avec 0 % de perte. Les temps de réponse affichés sont compris entre 0,795 ms et 2,537 ms. La communication IP entre le client Linux (192.168.1.23) et le serveur Windows (192.168.1.24) est donc fonctionnelle.

<p align="center"><img src="images/figure-10.jpeg" width="700"></p>

<p align="center"><em>Figure 10 — Test ping réussi : quatre paquets reçus et aucune perte.</em></p>

### 3.2. Vérification du port RDP

La commande nc -zv 192.168.1.24 3389 teste l’ouverture du port TCP 3389 sur le serveur. Le terminal affiche « succeeded », ce qui confirme que le client Linux peut établir une connexion TCP vers ce port. Ce résultat valide l’accessibilité réseau du service, mais ne prouve pas à lui seul que l’authentification RDP aboutira.

## 4. Tentative de connexion avec Remmina

Remmina est utilisé comme client RDP sous Ubuntu. Le profil de connexion rapide cible l’adresse 192.168.1.24 avec le protocole RDP. La fenêtre de Remmina affiche bien une entrée de connexion vers cette adresse. Toutefois, les journaux visibles en arrière-plan comportent des erreurs liées à l’authentification et à la fermeture de session. La capture de l’écran Windows indique également qu’un autre utilisateur est déjà connecté et qu’une nouvelle connexion peut entraîner sa déconnexion.

<p align="center"><img src="images/figure-11.jpeg" width="700"></p>

<p align="center"><em>Figure 11 — Profil de connexion Remmina vers 192.168.1.24 et messages d’erreur consignés dans le terminal.</em></p>

<p align="center"><img src="images/figure-12.jpeg" width="700"></p>

<p align="center"><em>Figure 12 — Écran Windows signalant qu’un autre utilisateur est déjà connecté et demandant confirmation avant de poursuivre.</em></p>

<p align="center"><img src="images/figure-13.jpeg" width="700"></p>

<p align="center"><img src="images/figure-14.jpeg" width="700"></p>

Ces éléments montrent que le client atteint le serveur et amorce le processus RDP, mais que la session distante n’est pas démontrée comme étant pleinement opérationnelle dans les captures fournies. Les causes possibles à examiner sont les identifiants saisis, les droits du compte, le format du nom d’utilisateur, une session déjà ouverte sur le serveur ou les paramètres d’authentification.

## 5. Analyse des résultats et difficultés rencontrées

Les vérifications réseau sont positives : le serveur répond au ping et le port TCP 3389 est accessible depuis Ubuntu. Le service TermService est également indiqué comme démarré. Ces observations permettent d’écarter, à ce stade, une absence totale de connectivité entre les deux machines. Deux difficultés apparaissent néanmoins. Premièrement, la tentative de modification du compte fayen échoue avec le code d’erreur système 5, ce qui révèle un problème de privilèges administrateur. Deuxièmement, Remmina journalise des erreurs d’ouverture ou de fermeture de session, et Windows signale qu’un autre utilisateur est connecté. La réussite du test réseau ne doit donc pas être confondue avec la réussite de l’ouverture d’une session interactive.

## Conclusion

Ce TP a permis de configurer et de vérifier plusieurs éléments essentiels d’un environnement RDP : compatibilité de Windows 10 Professionnel, écoute sur le port standard 3389, démarrage du service TermService, présence d’un utilisateur dans le groupe dédié et autorisation du Bureau à distance sur le profil réseau privé. Les tests effectués depuis Ubuntu confirment que le serveur est joignable et que le port TCP 3389 est accessible. Cependant, les captures de Remmina font apparaître des difficultés au stade de l’authentification ou de la gestion de la session. Le travail est donc validé au niveau de la configuration et de la connectivité réseau, tandis que la connexion interactive complète reste à finaliser.
