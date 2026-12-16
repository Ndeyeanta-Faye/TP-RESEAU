# TP 5 : Mise en place d’un serveur DNS avec BIND9

Université Cheikh Anta Diop de Dakar (UCAD), École Supérieure Polytechnique (ESP), Département Génie Informatique
Licence 3 GLSI-C, année universitaire 2026-2027
Module : Services Réseaux Avancés, Dr. Kéba GUEYE
Réalisé par : Ndèye Anta FAYE

Version PDF du rapport : [Rapport_TP_DNS_BIND9_Ndeye_Anta_FAYE.pdf](Rapport_TP_DNS_BIND9_Ndeye_Anta_FAYE.pdf)

## Table des matières

- [Introduction](#introduction)
- [1. Environnement de travail](#1-environnement-de-travail)
  - [1.1. Architecture du TP](#11-architecture-du-tp)
  - [1.2. Configuration réseau du serveur](#12-configuration-réseau-du-serveur)
- [2. Exploration de la hiérarchie DNS](#2-exploration-de-la-hiérarchie-dns)
  - [2.1. Les serveurs racine](#21-les-serveurs-racine)
  - [2.2. Le domaine .sn et la délégation de esp.sn](#22-le-domaine-sn-et-la-délégation-de-espsn)
  - [2.3. Réponse non autoritaire et réponse faisant autorité](#23-réponse-non-autoritaire-et-réponse-faisant-autorité)
  - [2.4. Résolution itérative avec dig +trace](#24-résolution-itérative-avec-dig-trace)
- [3. Installation et configuration de BIND9](#3-installation-et-configuration-de-bind9)
  - [3.1. Installation et état du service](#31-installation-et-état-du-service)
  - [3.2. Options du serveur (named.conf.options)](#32-options-du-serveur-namedconfoptions)
  - [3.3. Déclaration des zones (named.conf.local)](#33-déclaration-des-zones-namedconflocal)
  - [3.4. Fichier de zone directe](#34-fichier-de-zone-directe)
  - [3.5. Fichier de zone inverse](#35-fichier-de-zone-inverse)
- [4. Vérification et application de la configuration](#4-vérification-et-application-de-la-configuration)
  - [4.1. Vérification de la syntaxe](#41-vérification-de-la-syntaxe)
  - [4.2. Erreur provoquée volontairement](#42-erreur-provoquée-volontairement)
  - [4.3. Redémarrage et journal du service](#43-redémarrage-et-journal-du-service)
- [5. Tests de résolution](#5-tests-de-résolution)
  - [5.1. Configuration du résolveur du serveur](#51-configuration-du-résolveur-du-serveur)
  - [5.2. Enregistrement A](#52-enregistrement-a)
  - [5.3. Alias CNAME](#53-alias-cname)
  - [5.4. Enregistrement MX](#54-enregistrement-mx)
  - [5.5. Domaine externe et effet du cache](#55-domaine-externe-et-effet-du-cache)
  - [5.6. Résolution inverse](#56-résolution-inverse)
  - [5.7. Nom inexistant et transfert de zone](#57-nom-inexistant-et-transfert-de-zone)
  - [5.8. Test depuis le poste client](#58-test-depuis-le-poste-client)
- [6. Sécurité du serveur DNS](#6-sécurité-du-serveur-dns)
- [7. Difficultés rencontrées et solutions](#7-difficultés-rencontrées-et-solutions)
- [8. Bilan des vérifications](#8-bilan-des-vérifications)
- [Conclusion](#conclusion)

## Introduction

Les machines d’un réseau communiquent à l’aide d’adresses IP, difficiles à mémoriser et susceptibles de changer. Le DNS (Domain Name System), défini par les RFC 1034 et 1035, fait correspondre des noms lisibles, comme www.esp.sn, aux adresses IP. Il s’agit d’un service réparti et hiérarchique : la racine délègue les domaines de premier niveau (.com, .sn…), qui délèguent à leur tour les domaines de second niveau.

Ce travail pratique se déroule en deux temps. Nous explorons d’abord la hiérarchie DNS réelle, des serveurs racine jusqu’au domaine esp.sn, afin d’observer la délégation, les réponses faisant autorité et la résolution itérative. Nous mettons ensuite en place un serveur DNS avec BIND9 sous Ubuntu : configuration du résolveur, création d’une zone directe polytech.local et d’une zone inverse, vérification de la syntaxe, puis tests de résolution avec dig et nslookup depuis le serveur et depuis un poste client.

## 1. Environnement de travail

### 1.1. Architecture du TP

Le TP utilise deux machines virtuelles VirtualBox connectées en mode pont au réseau local 192.168.1.0/24, dont la passerelle et le serveur DHCP sont assurés par la box Internet (192.168.1.1). Le serveur a besoin d’un accès Internet pour relayer les requêtes externes vers les forwarders et pour l’exploration de la hiérarchie DNS.

| Machine | Rôle | Système | Adresse IP |
|---|---|---|---|
| antaUbuntu | Serveur DNS BIND9 (ns1.polytech.local) | Ubuntu 26.04.1 LTS, BIND 9.20.24 | 192.168.1.43 |
| Client 1 | Poste client | Tiny Core Linux (live) | 192.168.1.51 |
| Box Internet | Passerelle et DHCP du réseau local | – | 192.168.1.1 |

La zone polytech.local contient le serveur de noms ns1 (192.168.1.43), un serveur web www (192.168.1.8) avec son alias web, un serveur de messagerie mail (192.168.1.7) et le poste client1.

### 1.2. Configuration réseau du serveur

Le serveur avait été utilisé lors du TP précédent comme serveur DHCP Kea sur un réseau interne. Le service kea-dhcp4-server a été arrêté et désactivé afin qu’il ne distribue pas d’adresses sur le réseau local, puis la carte réseau a été repassée en mode pont. Le serveur obtient alors l’adresse 192.168.1.43 et accède à Internet, comme le montre le ping vers 8.8.8.8.

<p align="center"><img src="images/figure-01.png" width="750"><br><em>Figure 1 : adresse IP, route par défaut et accès Internet du serveur</em></p>

## 2. Exploration de la hiérarchie DNS

### 2.1. Les serveurs racine

La requête de type NS sur la racine « . » renvoie les treize serveurs racine, nommés de a à m.root-servers.net, avec leurs adresses IPv4 et IPv6. La réponse est marquée « Non-authoritative » : elle provient du cache du résolveur local (systemd-resolved, puis la box) et non d’un serveur racine lui-même. L’ordre des serveurs change d’une requête à l’autre. BIND connaît cette liste dès son démarrage grâce au fichier root.hints.

```bash
nslookup -type=NS .
```

<p align="center"><img src="images/figure-02.png" width="750"><br><em>Figure 2 : les treize serveurs racine</em></p>

### 2.2. Le domaine .sn et la délégation de esp.sn

Le domaine national .sn est servi par six serveurs faisant autorité, hébergés au Sénégal (ns.ucad.sn, ns1.sonatel.sn, ns-pch.nic.sn) et à l’étranger (AFNIC, IRD, RIPE NCC). Leur TTL de 3600 secondes indique que les résolveurs conservent cette liste une heure. La zone esp.sn est déléguée aux serveurs dns.ucad.sn et ns.ucad.sn : le domaine appartient à l’ESP, mais sa zone est hébergée par l’UCAD.

```bash
dig NS sn. +noall +answer +stats
dig NS esp.sn. @dns.ucad.sn +norec +noall +answer +additional
```

<p align="center"><img src="images/figure-03.png" width="750"><br><em>Figure 3 : serveurs faisant autorité pour .sn et pour esp.sn</em></p>

### 2.3. Réponse non autoritaire et réponse faisant autorité

Interrogé par l’intermédiaire du résolveur public 8.8.8.8, le nom esp.sn renvoie l’adresse 179.237.115.52 avec la mention « Non-authoritative answer » : la réponse vient du cache de Google. Pour l’exercice demandé, la même requête a été envoyée directement au serveur ns.ucad.sn. Celui-ci répond SERVFAIL : au moment du test, il n’était pas en mesure de servir la zone esp.sn alors qu’il figure dans la délégation.

<p align="center"><img src="images/figure-04.png" width="750"><br><em>Figure 4 : réponses de 8.8.8.8 et échec de ns.ucad.sn</em></p>

Le second serveur de la délégation, dns.ucad.sn, répond correctement. La réponse ne porte pas la mention « Non-authoritative » et dig affiche le drapeau aa (authoritative answer). On constate aussi que www.esp.sn possède un TTL de 86400 secondes. Ce cas réel montre l’intérêt d’avoir plusieurs serveurs faisant autorité pour une même zone : la défaillance de l’un est compensée par l’autre.

```bash
nslookup www.esp.sn dns.ucad.sn
dig www.esp.sn @dns.ucad.sn +norec
```

<p align="center"><img src="images/figure-05.png" width="750"><br><em>Figure 5 : réponse faisant autorité (drapeau aa) de dns.ucad.sn</em></p>

### 2.4. Résolution itérative avec dig +trace

L’option +trace fait suivre à dig la résolution itérative étape par étape, comme le ferait un résolveur récursif. La racine renvoie les serveurs du TLD .sn, un serveur de .sn (ici dns-tld.ird.fr) renvoie les serveurs de esp.sn, et enfin dns.ucad.sn fournit l’enregistrement A de www.esp.sn. Chaque étape correspond à une requête vers un niveau plus bas de l’arborescence.

```bash
dig +trace www.esp.sn
```

<p align="center"><img src="images/figure-06.png" width="750"><br><em>Figure 6 : résolution itérative de www.esp.sn</em></p>

## 3. Installation et configuration de BIND9

### 3.1. Installation et état du service

Les paquets bind9, bind9-utils, bind9-dnsutils et bind9-doc sont installés depuis les dépôts Ubuntu (version 9.20.24). Le service named est actif et activé au démarrage. La commande ss montre les sockets d’écoute sur le port 53. Avant la mise à jour de la configuration, named n’écoutait que sur 127.0.0.1 : l’adresse 192.168.1.48 indiquée dans listen-on n’existait plus, le serveur ayant reçu une nouvelle adresse de la box.

<p align="center"><img src="images/figure-07.png" width="750"><br><em>Figure 7 : version de BIND, état de named et ports d’écoute</em></p>

### 3.2. Options du serveur (named.conf.options)

Une copie de sauvegarde du répertoire /etc/bind a été faite avant toute modification. Dans named.conf.options :

- listen-on définit les adresses d’écoute : la boucle locale et l’adresse du serveur, mise à jour en 192.168.1.43 ;
- allow-query et allow-recursion limitent le service et la récursion à la machine elle-même et au réseau 192.168.1.0/24. Sans cette restriction, le serveur deviendrait un résolveur ouvert, exploitable pour des attaques par amplification ;
- forwarders transmet les requêtes pour les domaines externes aux résolveurs 8.8.8.8 et 1.1.1.1 ;
- allow-transfer { none; } a été ajouté pour interdire les transferts de zone, aucun serveur secondaire n’étant prévu ;
- dnssec-validation auto active la validation DNSSEC des réponses obtenues.

### 3.3. Déclaration des zones (named.conf.local)

Le fichier named.conf.local déclare deux zones dont le serveur est maître (primaire) : la zone directe polytech.local et la zone inverse 1.168.192.in-addr.arpa. Le nom de la zone inverse reprend les trois premiers octets du réseau écrits à l’envers, suivis du suffixe in-addr.arpa. Les fichiers de zone sont rangés dans /etc/bind/zones.

```conf
# /etc/bind/named.conf.options
options {
        directory "/var/cache/bind";
        listen-on { 127.0.0.1; 192.168.1.43; };
        allow-query { localhost; 192.168.1.0/24; };

        recursion yes;
        allow-recursion { localhost; 192.168.1.0/24; };
        forwarders { 8.8.8.8; 1.1.1.1; };
        allow-transfer { none; };
        dnssec-validation auto;
};

# /etc/bind/named.conf.local
zone "polytech.local" {
    type master;
    file "/etc/bind/zones/db.polytech.local";
};

zone "1.168.192.in-addr.arpa" {
    type master;
    file "/etc/bind/zones/db.192.168.1";
};
```

<p align="center"><img src="images/figure-08.png" width="750"><br><em>Figure 8 : options du serveur et déclaration des zones</em></p>

### 3.4. Fichier de zone directe

Le fichier db.polytech.local associe les noms aux adresses IP. Il commence par le TTL par défaut ($TTL 604800, soit une semaine) et l’enregistrement SOA, qui désigne le serveur primaire ns1.polytech.local et l’adresse de l’administrateur admin.polytech.local (qui représente admin@polytech.local). Viennent ensuite l’enregistrement NS, les enregistrements A, l’alias web (CNAME vers www) et l’enregistrement MX de priorité 10 vers mail.polytech.local.

Suite au changement d’adresse du serveur, l’enregistrement A de ns1 a été mis à jour (192.168.1.43) et le numéro de série incrémenté de 2026121401 à 2026121601. Ce numéro, au format AAAAMMJJNN, doit augmenter à chaque modification pour que les serveurs secondaires détectent la nouvelle version de la zone.

```dns
; /etc/bind/zones/db.polytech.local
$TTL  604800
@  IN  SOA ns1.polytech.local. admin.polytech.local. (
          2026121601  ; Serial (AAAAMMJJNN)
          604800      ; Refresh
          86400       ; Retry
          2419200     ; Expire
          604800 )    ; Negative Cache TTL
;Serveur de noms
@      IN  NS   ns1.polytech.local.

;Enregistrements A
ns1     IN A   192.168.1.43
www     IN A   192.168.1.8
mail    IN A   192.168.1.7
client1 IN A   192.168.1.7

;Alias
web  IN CNAME www

;Serveur de messagerie
@    IN MX 10 mail.polytech.local.
```

<p align="center"><img src="images/figure-09.png" width="750"><br><em>Figure 9 : fichier de zone directe db.polytech.local</em></p>

### 3.5. Fichier de zone inverse

Le fichier db.192.168.1 contient les enregistrements PTR, qui associent le dernier octet de l’adresse à un nom complet. Les noms se terminent par un point final : sans ce point, BIND ajouterait le nom de la zone. L’adresse 192.168.1.7 possède deux PTR (mail et client1) ; c’est autorisé, mais il est préférable de n’en garder qu’un, car les serveurs de messagerie vérifient la cohérence entre le nom et l’adresse.

```dns
; /etc/bind/zones/db.192.168.1
$TTL     604800
@   IN  SOA ns1.polytech.local. admin.polytech.local. (
          2026121601
          604800
          86400
          2419200
          604800 )

@           IN NS   ns1.polytech.local.

43          IN PTR  ns1.polytech.local.
8           IN PTR  www.polytech.local.
7           IN PTR  mail.polytech.local.
7           IN PTR  client1.polytech.local.
```

<p align="center"><img src="images/figure-10.png" width="750"><br><em>Figure 10 : fichier de zone inverse db.192.168.1</em></p>

## 4. Vérification et application de la configuration

### 4.1. Vérification de la syntaxe

Avant tout redémarrage, named-checkconf vérifie les fichiers de configuration et named-checkzone vérifie chaque fichier de zone. Les deux zones sont chargées avec le numéro de série 2026121601 et le résultat est OK.

```bash
named-checkconf
named-checkzone polytech.local /etc/bind/zones/db.polytech.local
named-checkzone 1.168.192.in-addr.arpa /etc/bind/zones/db.192.168.1
```

<p align="center"><img src="images/figure-11.png" width="750"><br><em>Figure 11 : vérification de la configuration et des zones</em></p>

### 4.2. Erreur provoquée volontairement

Pour observer le comportement de BIND en cas d’erreur, le point final de l’enregistrement NS a été retiré dans une copie de la zone. named-checkzone interprète alors le nom comme relatif et le complète en ns1.polytech.local.polytech.local. Ce nom n’ayant pas d’adresse, la zone n’est pas chargée. Cette vérification évite de redémarrer le service avec une zone invalide.

<p align="center"><img src="images/figure-12.png" width="750"><br><em>Figure 12 : zone refusée après suppression du point final</em></p>

### 4.3. Redémarrage et journal du service

Le service named est ensuite redémarré. Le journal confirme l’écoute sur 192.168.1.43, port 53, le chargement des zones 1.168.192.in-addr.arpa et polytech.local avec le numéro de série 2026121601, puis le message « all zones loaded » et « running ».

```bash
systemctl restart named
systemctl status named
journalctl -u named
```

<p align="center"><img src="images/figure-13.png" width="750"><br><em>Figure 13 : redémarrage de named et chargement des zones</em></p>

## 5. Tests de résolution

### 5.1. Configuration du résolveur du serveur

Le fichier /etc/resolv.conf du serveur a été modifié pour utiliser le serveur BIND (nameserver 192.168.1.43) et ajouter le domaine de recherche polytech.local. Sous Ubuntu, ce fichier est géré par systemd-resolved : la modification est temporaire et sera remplacée au prochain redémarrage, ce qui suffit pour les tests.

<p align="center"><img src="images/figure-14.png" width="750"><br><em>Figure 14 : résolveur pointant vers le serveur BIND</em></p>

### 5.2. Enregistrement A

La requête dig www.polytech.local renvoie le statut NOERROR et l’adresse 192.168.1.8. Le drapeau aa est présent : le serveur fait autorité sur la zone. dig signale que le suffixe .local est normalement réservé au multicast DNS (mDNS) ; cet avertissement est sans conséquence ici, mais un vrai déploiement utiliserait plutôt un domaine comme home.arpa ou un sous-domaine réel.

```bash
dig www.polytech.local
dig @192.168.1.43 web.polytech.local
dig MX polytech.local
dig -x 192.168.1.8
```

<p align="center"><img src="images/figure-15.png" width="750"><br><em>Figure 15 : résolution de www.polytech.local</em></p>

### 5.3. Alias CNAME

La requête sur web.polytech.local renvoie deux enregistrements : le CNAME vers www.polytech.local, puis l’enregistrement A de ce dernier. Le serveur résout lui-même l’alias dans la même réponse.

<p align="center"><img src="images/figure-16.png" width="750"><br><em>Figure 16 : résolution de l’alias web.polytech.local</em></p>

### 5.4. Enregistrement MX

La requête de type MX sur polytech.local renvoie le serveur de messagerie mail.polytech.local avec la priorité 10. La section ADDITIONAL donne déjà son adresse (192.168.1.7), ce qui évite au client une requête supplémentaire.

<p align="center"><img src="images/figure-17.png" width="750"><br><em>Figure 17 : enregistrement MX de polytech.local</em></p>

### 5.5. Domaine externe et effet du cache

Un nom externe (wikipedia.org) a été demandé deux fois de suite. Le drapeau aa est absent : le serveur ne fait pas autorité sur ce domaine et a obtenu la réponse par ses forwarders. La première requête prend 184 ms, la seconde 0 ms : la réponse est servie depuis le cache de BIND, pour la durée indiquée par son TTL.

<p align="center"><img src="images/figure-18.png" width="750"><br><em>Figure 18 : première et seconde requête vers wikipedia.org</em></p>

### 5.6. Résolution inverse

La commande dig -x 192.168.1.8 interroge le nom 8.1.168.192.in-addr.arpa de type PTR et obtient www.polytech.local, avec le drapeau aa. La zone inverse fonctionne.

<p align="center"><img src="images/figure-19.png" width="750"><br><em>Figure 19 : résolution inverse de 192.168.1.8</em></p>

### 5.7. Nom inexistant et transfert de zone

Pour un nom absent de la zone, le serveur répond NXDOMAIN et joint l’enregistrement SOA dans la section AUTHORITY ; le dernier champ du SOA (604800) indique la durée de mise en cache de cette réponse négative. La résolution inverse de 192.168.1.43 renvoie ns1.polytech.local. Enfin, la demande de transfert de zone complet (AXFR) échoue (« Transfer failed ») grâce à la directive allow-transfer { none; }.

```bash
dig inexistant.polytech.local
dig AXFR polytech.local @192.168.1.43
```

<p align="center"><img src="images/figure-20.png" width="750"><br><em>Figure 20 : réponse NXDOMAIN et transfert de zone refusé</em></p>

### 5.8. Test depuis le poste client

Client 1 obtient l’adresse 192.168.1.51 de la box, puis interroge directement le serveur 192.168.1.43 avec nslookup. Il résout www.polytech.local, l’alias web.polytech.local et l’adresse 192.168.1.7 (résolution inverse). nslookup affiche aussi le nom du serveur, ns1.polytech.local, obtenu par résolution inverse. Le service DNS est donc accessible aux autres machines du réseau local.

<p align="center"><img src="images/figure-21.png" width="600"><br><em>Figure 21 : résolutions effectuées depuis Client 1</em></p>

## 6. Sécurité du serveur DNS

Plusieurs mesures de la configuration répondent aux menaces présentées dans le cours :

- Résolveur ouvert et attaques par amplification : allow-query et allow-recursion limitent le service au réseau local.
- Transfert de zone non autorisé : allow-transfer { none; } empêche un tiers de récupérer la zone complète, comme l’a montré l’échec de l’AXFR.
- Empoisonnement de cache : dnssec-validation auto permet à BIND de vérifier les signatures DNSSEC des domaines signés ; le journal montre d’ailleurs que les clés de confiance de la racine (20326 et 38696) sont chargées.
- Erreurs de configuration : named-checkconf et named-checkzone permettent de détecter une zone invalide avant de l’appliquer.

## 7. Difficultés rencontrées et solutions

- Serveur DHCP Kea encore actif depuis le TP précédent : il aurait distribué des adresses sur le réseau local. Solution : arrêt et désactivation de kea-dhcp4-server avant le passage en mode pont.
- Changement d’adresse du serveur (192.168.1.48 devenue 192.168.1.43) : named n’écoutait plus que sur la boucle locale. Solution : mise à jour de listen-on et de l’enregistrement ns1, et incrémentation du numéro de série.
- Serveur ns.ucad.sn en échec (SERVFAIL) pour esp.sn : la réponse faisant autorité a été obtenue auprès du second serveur de la délégation, dns.ucad.sn.
- Messages « network unreachable » dans le journal : ils concernent les tentatives de BIND d’utiliser IPv6, absent du réseau local, et sont sans effet sur le service.

## 8. Bilan des vérifications

| Vérification | Résultat |
|---|---|
| Exploration de la hiérarchie DNS | 13 serveurs racine, 6 serveurs pour .sn, délégation de esp.sn à l’UCAD |
| Réponse faisant autorité pour www.esp.sn | Drapeau aa obtenu auprès de dns.ucad.sn |
| Syntaxe de la configuration et des zones | named-checkconf et named-checkzone : OK |
| Erreur volontaire (point final retiré) | Zone refusée : not loaded due to errors |
| Résolution A, CNAME, MX | NOERROR avec drapeau aa |
| Résolution d’un domaine externe | Réponse sans aa, 184 ms puis 0 ms grâce au cache |
| Résolution inverse (PTR) | 192.168.1.8 → www.polytech.local |
| Nom inexistant et transfert de zone | NXDOMAIN avec SOA ; AXFR refusé |
| Accès depuis un poste client | Résolutions réussies depuis Client 1 |

## Conclusion

Ce travail pratique nous a permis de comprendre le fonctionnement du DNS, de la hiérarchie mondiale jusqu’à un serveur local. L’exploration des serveurs racine, du domaine .sn et de esp.sn a mis en évidence la délégation entre zones, la différence entre une réponse issue d’un cache et une réponse faisant autorité, ainsi que la résolution itérative. Elle a aussi montré concrètement l’intérêt de la redondance, l’un des deux serveurs de esp.sn étant en échec au moment du test.

Nous avons ensuite configuré BIND9 comme serveur primaire des zones polytech.local et 1.168.192.in-addr.arpa, tout en limitant la récursion au réseau local et en interdisant les transferts de zone. Les vérifications avec named-checkconf et named-checkzone, notamment sur une erreur provoquée, ont montré l’importance du point final et du numéro de série. Enfin, les tests avec dig et nslookup, depuis le serveur et depuis un poste client, ont validé la résolution directe, inverse, des alias et de la messagerie, ainsi que le rôle du cache pour les domaines externes.
