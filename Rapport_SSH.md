# DGI-ESP / UCAD --- Licence AGL 6C

**Services Réseaux Avancés**\
**Enseignant :** Dr. GUEYE

# Rapport de TP : Mise en place du protocole SSH

**Réalisé par :** Ndeye Anta Faye et Aicha Diouf

## 1. Introduction

SSH (Secure Shell) est un protocole qui permet d'ouvrir une session à
distance sur une machine, de transférer des fichiers et de faire passer
d'autres protocoles dans un canal chiffré. Il utilise par défaut le port
TCP 22. Ce TP comporte quatre étapes : installer un serveur SSH, s'y
connecter depuis un client, configurer l'authentification par clés et
créer des tunnels SSH.

## 2. Environnement de travail

-   **Serveur :** machine virtuelle Ubuntu 26.10 sous VirtualBox (nom
    d'hôte `aicha-diouf-VirtualBox`), adresse `10.163.36.228`.
-   **Client :** PC Windows (adresse `10.163.36.133`), qui utilise le
    client OpenSSH intégré à PowerShell.

Les deux machines sont sur le même réseau local. Un ping dans chaque
sens confirme qu'elles communiquent.

*Figure 1 : Ping de la machine virtuelle vers le poste Windows
(10.163.36.133).*

![Capture d’écran — page-01-image-01](images/page-01-image-01.png)

*Figure 2 : Ping du poste Windows vers la machine virtuelle (4 paquets
reçus, 0 % de perte).*

![Capture d’écran — page-01-image-02](images/page-01-image-02.jpeg)

## 3. Étape 1 : Installation du serveur SSH

Sur la machine virtuelle, nous avons installé le paquet `openssh-server`
(déjà présent dans sa dernière version), puis activé le service au
démarrage et vérifié son état.

``` bash
sudo apt update
sudo apt install openssh-server
sudo systemctl enable ssh
sudo systemctl start ssh
sudo systemctl status ssh
sudo ss -tlnp | grep :22
```

Le service est « enabled » et « active (running) ». La commande `ss`
montre que `sshd` écoute sur le port 22 en IPv4 (`0.0.0.0:22`) et en
IPv6 (`[::]:22`) : le serveur est opérationnel.

*Figure 3 : Installation, état du service ssh et port 22 en écoute.*

![Capture d’écran — page-02-image-01](images/page-02-image-01.png)

## 4. Étape 2 : Connexion SSH depuis le client

Depuis PowerShell sur le poste Windows, nous avons d'abord testé l'accès
au port 22 avec `Test-NetConnection` (`TcpTestSucceeded : True`), puis
ouvert une session avec la syntaxe `ssh utilisateur@adresse_ip`.

``` powershell
Test-NetConnection 10.163.36.228 -Port 22
ssh aicha-diouf@10.163.36.228
```

À la première connexion, le client indique que l'authenticité de l'hôte
ne peut pas être établie car sa clé ED25519 est inconnue. Après
confirmation par « yes », l'empreinte est enregistrée dans le fichier
`known_hosts` : lors des connexions suivantes, le client la comparera à
celle reçue pour détecter une usurpation du serveur. Le premier mot de
passe saisi a été refusé (`Permission denied`), le second a été accepté
et la session s'est ouverte.

*Figure 4 : Test du port 22 et première connexion SSH depuis Windows.*

![Capture d’écran — page-03-image-01](images/page-03-image-01.jpeg)

## 5. Étape 3 : Configuration des clés SSH

L'authentification par clés remplace le mot de passe par une paire de
clés : la clé privée reste secrète sur la machine de l'utilisateur, la
clé publique est copiée sur la machine à laquelle on veut se connecter.

### 5.1 Génération de la paire de clés

Sur le poste Windows, nous avons généré une paire de clés ED25519, en
acceptant l'emplacement par défaut. Les fichiers `id_ed25519` (clé
privée, à ne jamais partager) et `id_ed25519.pub` (clé publique) sont
créés dans le dossier `.ssh`.

``` bash
ssh-keygen -t ed25519
```

*Figure 5 : Génération de la paire de clés ED25519 sur Windows.*

![Capture d’écran — page-04-image-01](images/page-04-image-01.jpeg)

### 5.2 Copie de la clé publique avec scp

La commande `scp` copie un fichier à travers SSH. Ici, elle récupère le
fichier `id_ed25519.pub` depuis le dossier `.ssh` de la machine
virtuelle ; le fichier est bien présent sur le poste Windows (116
octets).

``` bash
scp aicha-diouf@10.163.36.228:/home/aicha-diouf/.ssh/id_ed25519.pub .
```

*Figure 6 : Transfert d'une clé publique avec scp et vérification avec
dir.*

![Capture d’écran — page-04-image-02](images/page-04-image-02.jpeg)

### 5.3 Autorisation de la clé sur le serveur

Pour que le serveur accepte une clé, son contenu doit être ajouté au
fichier `~/.ssh/authorized_keys` du compte visé. Sur la machine
virtuelle, nous avons listé le dossier `.ssh` puis ajouté la clé
publique à ce fichier.

``` bash
ls
cat ~/id_ed25519.pub >> ~/.ssh/authorized_keys
```

*Figure 7 : Ajout de la clé publique au fichier authorized_keys.*

![Capture d’écran — page-04-image-03](images/page-04-image-03.png)

### 5.4 Test de la connexion par clé

De retour sur le poste Windows, la commande `ssh` ouvre la session
directement, sans demande de mot de passe. L'affichage du fichier
`authorized_keys` sur le serveur montre la clé du client
(`fayen@DESKTOP-GIHEQUD`) parmi les clés autorisées.

``` bash
ssh aicha-diouf@10.163.36.228
cat ~/.ssh/authorized_keys
```

*Figure 8 : Connexion sans mot de passe et contenu de authorized_keys.*

![Capture d’écran — page-05-image-01](images/page-05-image-01.jpeg)

## 6. Étape 4 : Tunnels SSH

Un tunnel SSH fait passer le trafic d'un autre protocole (HTTP,
MySQL...) à l'intérieur d'une connexion SSH chiffrée. Nous utilisons la
redirection de port locale :

``` bash
ssh -L port_local:hôte_distant:port_distant utilisateur@serveur
```

### 6.1 Tunnel vers le serveur web (Apache)

Le serveur web Apache écoute sur le port 80 de la machine virtuelle. Le
tunnel redirige le port 1024 du client vers ce port 80 :

``` bash
ssh -L 1024:127.0.0.1:80 aicha-diouf@10.163.36.228
```

Tant que la session SSH reste ouverte, l'adresse `http://localhost:1024`
affiche dans le navigateur la page par défaut d'Apache2 du serveur
distant (« It works! »).

*Figure 9 : Page Apache2 du serveur affichée à travers le tunnel
(`http://localhost:1024`).*

![Capture d’écran — page-06-image-01](images/page-06-image-01.jpeg)

### 6.2 Tunnel vers la base de données

De la même façon, le port local 3307 est redirigé vers le port 3306 du
serveur, où écoute la base de données. Le port 3307 est choisi car le
3306 peut déjà être occupé en local.

``` bash
ssh -L 3307:127.0.0.1:3306 aicha-diouf@10.163.36.228
```

Sur le client Windows, `Test-NetConnection 127.0.0.1 -Port 3307` renvoie
`TcpTestSucceeded : True` : le port local est bien ouvert et relié au
serveur par le tunnel.

*Figure 10 : Tunnel vers le port 3306 du serveur et test du port local
3307.*

![Capture d’écran — page-06-image-02](images/page-06-image-02.jpeg)

## 7. Remarques de sécurité

-   Une clé privée ne doit jamais être partagée ; seule la clé publique
    circule.
-   Protéger la clé privée par une phrase secrète est recommandé en
    pratique.
-   Une fois l'authentification par clé validée, on peut désactiver les
    mots de passe dans `/etc/ssh/sshd_config`
    (`PasswordAuthentication no`).

## 8. Conclusion

Ce TP nous a permis d'installer et de vérifier un serveur OpenSSH, de
nous y connecter depuis un client Windows, de mettre en place
l'authentification par clé publique et d'utiliser des tunnels SSH pour
atteindre un serveur web et une base de données à travers un canal
chiffré.
