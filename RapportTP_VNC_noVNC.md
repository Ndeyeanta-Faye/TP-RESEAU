# SERVICES RÉSEAUX AVANCÉS

# RAPPORT DE TRAVAUX PRATIQUES

## Configuration et utilisation de VNC et noVNC

**Étudiante :** Ndèye Anta Faye\
**Classe :** L3GLSIC

------------------------------------------------------------------------

## INTRODUCTION

L'administration à distance occupe une place importante dans la gestion
des systèmes informatiques. Elle permet à un utilisateur ou à un
administrateur d'accéder à une machine et de la contrôler sans être
physiquement présent devant celle-ci.

Ce travail pratique porte sur la configuration et l'utilisation de VNC
et de noVNC sous Linux. VNC permet de partager et de contrôler un
environnement graphique à distance. noVNC rend cet accès possible depuis
un navigateur Web, sans imposer l'installation d'un logiciel client VNC
sur le poste utilisé.

Le travail consiste à préparer un serveur VNC, à configurer
l'environnement graphique, à installer noVNC et son composant de
communication Websockify, puis à tester l'accès distant. Le TP aborde
également la sécurisation de la connexion au moyen d'un tunnel SSH.

## 1. INSTALLATION ET CONFIGURATION DE VNC

### 1.1. Mise à jour du système

La première opération consiste à actualiser la liste des paquets
disponibles et à installer les mises à jour du système. Cette
préparation permet de réduire les problèmes liés à des paquets obsolètes
avant l'installation des outils.

### 1.2. Installation de TigerVNC

TigerVNC est le serveur utilisé pour rendre possible le contrôle
graphique à distance. Son installation prépare la machine Ubuntu à
accepter des connexions VNC.

### 1.3. Installation de l'environnement XFCE

XFCE est un environnement de bureau léger. Il fournit l'interface
graphique qui sera affichée lors de la connexion distante. Son
utilisation est adaptée à une session VNC car il limite la consommation
de ressources par rapport à certains environnements plus lourds.

### 1.4. Initialisation de la session VNC

Une première session VNC est créée afin de générer la configuration
initiale et de définir le mot de passe d'accès. Dans la configuration du
TP, la session numéro 1 correspond généralement au port 5901. Toutefois,
celle-ci étant déjà occupée, la session 2 et le port 5902 ont été
utilisés.

### 1.5. Configuration du démarrage de XFCE

Le fichier de démarrage de VNC est configuré pour lancer l'environnement
XFCE lors de l'ouverture d'une session distante. Il est ensuite rendu
exécutable afin que le serveur puisse l'utiliser. Cette étape permet
d'associer la session VNC à un bureau graphique utilisable.

### 1.6. Redémarrage du serveur VNC

Après la configuration du fichier de démarrage, la session VNC est
arrêtée puis relancée afin que les modifications soient prises en
compte.

### 1.7. Vérification de l'accès VNC

Une connexion est effectuée à partir d'un client VNC en indiquant
l'adresse IP du serveur et le port correspondant à la session. Le mot de
passe défini lors de l'initialisation est utilisé pour accéder au bureau
distant.

## 2. INSTALLATION ET CONFIGURATION DE noVNC

### 2.1. Récupération du dépôt noVNC

Git est utilisé pour récupérer le dépôt officiel de noVNC. Les fichiers
du projet sont placés dans le répertoire choisi sur le serveur, puis
l'utilisateur se positionne dans le dossier noVNC pour poursuivre la
configuration.



![Capture d’écran — page-02-image-01](images/page-02-image-01.jpeg)

![Capture d’écran — page-03-image-01](images/page-03-image-01.jpeg)

![Capture d’écran — page-03-image-02](images/page-03-image-02.jpeg)

### 2.2. Installation de Websockify

Websockify est le composant qui assure le relais entre les WebSockets
utilisés par le navigateur et le serveur VNC. Le navigateur ne
communique donc pas directement avec le serveur VNC selon le même
mécanisme qu'un client VNC classique : Websockify assure l'adaptation et
le transfert des échanges.



![Capture d’écran — page-04-image-01](images/page-04-image-01.jpeg)

![Capture d’écran — page-05-image-01](images/page-05-image-01.jpeg)

![Capture d’écran — page-05-image-02](images/page-05-image-02.jpeg)

### 2.3. Préparation de la session VNC

La session VNC est initialisée et le fichier de démarrage est vérifié
afin que l'environnement XFCE soit lancé correctement. La session est
ensuite redémarrée pour appliquer la configuration.

### 2.4. Lancement du service noVNC

Le service noVNC est lancé depuis son répertoire d'installation. Il est
configuré pour se connecter au serveur VNC local sur le port 5902. Le
service Web noVNC est généralement accessible sur le port 6080.



![Capture d’écran — page-05-image-03](images/page-05-image-03.png)

![Capture d’écran — page-06-image-01](images/page-06-image-01.jpeg)

![Capture d’écran — page-06-image-02](images/page-06-image-02.jpeg)

### 2.5. Accès depuis le navigateur

Une fois le service lancé, l'adresse Web du serveur est saisie dans le
navigateur. L'interface noVNC apparaît et permet de demander une
connexion à la session VNC. Après authentification, le bureau Ubuntu
distant s'affiche dans la fenêtre du navigateur.



![Capture d’écran — page-07-image-01](images/page-07-image-01.jpeg)

![Capture d’écran — page-07-image-02](images/page-07-image-02.jpeg)

![Capture d’écran — page-08-image-01](images/page-08-image-01.jpeg)

## 3. SÉCURISATION AVEC UN TUNNEL SSH

Le TP présente la possibilité de sécuriser l'accès en établissant un
tunnel SSH entre la machine cliente et le serveur. Le tunnel chiffre les
échanges qui transitent entre les deux machines et redirige le port
local du client vers le service noVNC du serveur. Une fois le tunnel
établi, l'accès au service se fait depuis l'adresse locale du client.

Cette étape est indiquée comme facultative dans le document du TP. Elle
doit être présentée comme réalisée uniquement si le tunnel a
effectivement été créé et testé.

## 4. TESTS ET VÉRIFICATIONS

### 4.1. Test de connexion

Le premier test consiste à accéder à noVNC depuis un navigateur, à
établir la connexion avec le mot de passe VNC et à vérifier que le
bureau distant apparaît. L'ouverture d'une application graphique permet
également de confirmer que les interactions avec la session distante
fonctionnent.

### 4.2. Vérification de la stabilité

Le document du TP demande également de redémarrer la machine afin
d'observer si les services VNC et noVNC démarrent automatiquement. Ce
test permet de distinguer le bon fonctionnement d'une session lancée
manuellement de la disponibilité automatique des services après
redémarrage. Si le démarrage automatique n'a pas été configuré ou
vérifié, il ne faut pas le déclarer comme validé.

## 5. QUESTIONS DE RÉFLEXION

### 5.1. Quelle est l'utilité de Websockify dans l'architecture de noVNC ?

Websockify sert d'intermédiaire entre le navigateur Web et le serveur
VNC. Le navigateur utilise les WebSockets pour communiquer avec noVNC,
tandis que le serveur VNC utilise le protocole VNC/RFB. Websockify
relaie les échanges entre ces deux côtés et permet ainsi au navigateur
de communiquer avec le serveur VNC. Il joue donc un rôle essentiel dans
l'architecture de noVNC.

### 5.2. Quelles sont les différences entre noVNC et les autres clients VNC standards ?

Les clients VNC standards sont généralement des applications qu'il faut
installer sur l'ordinateur client, par exemple un logiciel de
visualisation VNC. noVNC, au contraire, fonctionne dans un navigateur
Web compatible. Il permet donc d'accéder à une session VNC sans
installer un client VNC natif sur le poste utilisé. Dans son
architecture, noVNC s'appuie également sur WebSockets et Websockify pour
assurer la communication avec le serveur VNC.

### 5.3. Quels sont les avantages et les inconvénients de noVNC par rapport à une application VNC native ?

**Avantages**

-   Accès depuis un navigateur Web, sans installation d'un client VNC
    dédié.
-   Utilisation possible depuis différents systèmes disposant d'un
    navigateur compatible.
-   Accès pratique depuis plusieurs types d'appareils.
-   Centralisation de l'accès distant au moyen d'une interface Web.

**Inconvénients**

-   Dépendance à la disponibilité et à la compatibilité du navigateur
    Web.
-   Nécessité de configurer noVNC et Websockify sur le serveur.
-   La fluidité dépend notamment de la qualité du réseau et des
    ressources disponibles.
-   Une configuration de sécurité adaptée reste nécessaire pour protéger
    les communications et l'accès au bureau distant.

Ainsi, noVNC est particulièrement intéressant lorsque l'on souhaite
faciliter l'accès à distance sans installer de logiciel client. Une
application VNC native peut toutefois être préférable dans certains
contextes où l'on recherche des fonctions propres à un client ou une
intégration particulière.

## CONCLUSION

Ce travail pratique nous a permis d'étudier et de mettre en œuvre une
solution de contrôle à distance d'une machine Linux à l'aide de VNC et
de noVNC. La configuration de TigerVNC et de l'environnement XFCE permet
de rendre disponible une session graphique distante. L'installation de
noVNC et de Websockify permet ensuite d'accéder à cette session depuis
un navigateur Web.

Les tests de connexion permettent de vérifier l'accès au bureau distant
et l'utilisation des applications graphiques. Le TP met également en
évidence l'importance de la sécurisation des communications, notamment
au moyen d'un tunnel SSH. Cette manipulation nous a ainsi permis de
mieux comprendre les principes de l'administration à distance, le rôle
des différents composants et l'intérêt d'une solution multiplateforme
accessible depuis un navigateur.
