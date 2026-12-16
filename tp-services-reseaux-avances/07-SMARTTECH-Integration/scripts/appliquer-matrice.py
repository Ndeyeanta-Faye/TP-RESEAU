#!/usr/bin/env python3
"""Applique spec/matrice-droits.yaml sur srv (à lancer en root).

Crée ou met à jour, sans doublon :
  - les groupes Linux ;
  - les utilisateurs Linux (sans shell ni connexion) et leurs groupes ;
  - les comptes Samba (mot de passe aléatoire à la création) ;
  - les dossiers personnels et les dossiers partagés, avec leurs ACL ;
  - /etc/samba/smarttech-partages.conf, puis recharge Samba.

Le script est relançable : une 2e exécution ne change rien et n'échoue pas.
Aucun mot de passe n'est affiché ni écrit dans le dépôt : ceux des comptes
Samba sont rangés dans /home/anta/.smarttech/<utilisateur>.cred (mode 600),
lus ensuite par les tests depuis cli-linux via SSH par clé.

Usage : sudo ./appliquer-matrice.py [chemin/matrice-droits.yaml]
"""
import grp
import os
import pwd
import secrets
import subprocess
import sys

import yaml

ICI = os.path.dirname(os.path.abspath(__file__))
MATRICE = os.path.join(ICI, "..", "spec", "matrice-droits.yaml")
CONF_PARTAGES = "/etc/samba/smarttech-partages.conf"
HOMES = "/srv/samba/homes"
ADMIN = "anta"                                  # compte qui lit les identifiants de test
DOSSIER_CRED = f"/home/{ADMIN}/.smarttech"
NIVEAU = {"aucun": 0, "lecture": 1, "ecriture": 2}

changements = []


def lancer(*cmd, entree=None):
    """Exécute une commande ; arrête le script avec un message clair si elle échoue."""
    r = subprocess.run(cmd, input=entree, text=True, capture_output=True)
    if r.returncode != 0:
        sys.exit(f"ERREUR : {' '.join(cmd)}\n{r.stderr.strip()}")
    return r.stdout


def existe_groupe(nom):
    try:
        grp.getgrnam(nom)
        return True
    except KeyError:
        return False


def existe_utilisateur(nom):
    try:
        pwd.getpwnam(nom)
        return True
    except KeyError:
        return False


def droits_effectifs(matrice):
    """Pour chaque partage : {utilisateur: 'lecture'|'ecriture'} (les 'aucun' sont omis)."""
    resultat = {}
    for partage, p in matrice["partages"].items():
        droits = p.get("droits", {})
        par_user = {}
        for user, u in matrice["utilisateurs"].items():
            if user in droits:                      # droit individuel prioritaire
                niveau = droits[user]
            else:                                   # sinon le meilleur droit de ses groupes
                niveau = max((droits.get(g, "aucun") for g in u.get("groupes", [])),
                             key=NIVEAU.__getitem__, default="aucun")
            if NIVEAU[niveau] > 0:
                par_user[user] = niveau
        resultat[partage] = par_user
    return resultat


def verifier(matrice):
    for cle in ("groupes", "utilisateurs", "partages"):
        if cle not in matrice:
            sys.exit(f"ERREUR : section '{cle}' absente de la matrice")
    connus = set(matrice["groupes"]) | set(matrice["utilisateurs"])
    for user, u in matrice["utilisateurs"].items():
        for g in u.get("groupes", []):
            if g not in matrice["groupes"]:
                sys.exit(f"ERREUR : {user} est dans le groupe inconnu '{g}'")
    for partage, p in matrice["partages"].items():
        for qui, niveau in p.get("droits", {}).items():
            if qui not in connus:
                sys.exit(f"ERREUR : partage {partage} : '{qui}' n'est ni un groupe ni un utilisateur")
            if niveau not in NIVEAU:
                sys.exit(f"ERREUR : partage {partage} : droit '{niveau}' invalide")


def appliquer_groupes(matrice):
    for g in matrice["groupes"]:
        if not existe_groupe(g):
            lancer("groupadd", g)
            changements.append(f"groupe {g} créé")


def appliquer_utilisateurs(matrice):
    os.makedirs(HOMES, mode=0o755, exist_ok=True)
    os.makedirs(DOSSIER_CRED, mode=0o700, exist_ok=True)
    admin = pwd.getpwnam(ADMIN)
    os.chown(DOSSIER_CRED, admin.pw_uid, admin.pw_gid)
    os.chmod(DOSSIER_CRED, 0o700)
    comptes_samba = lancer("pdbedit", "-L", "-w")
    samba = {ligne.split(":")[0] for ligne in comptes_samba.splitlines() if ligne}

    for user, u in matrice["utilisateurs"].items():
        groupes = ",".join(u.get("groupes", []))
        # 1. Compte Linux sans shell (sert uniquement à Samba)
        if not existe_utilisateur(user):
            lancer("useradd", "-M", "-d", f"{HOMES}/{user}", "-s", "/usr/sbin/nologin",
                   "-c", u.get("nom", user), "-G", groupes, user)
            changements.append(f"utilisateur {user} créé")
        else:
            actuels = sorted(g.gr_name for g in grp.getgrall() if user in g.gr_mem)
            if actuels != sorted(u.get("groupes", [])):
                lancer("usermod", "-G", groupes, user)
                changements.append(f"groupes de {user} : {groupes}")

        # 2. Compte Samba (mot de passe aléatoire, jamais affiché)
        if user not in samba:
            mdp = secrets.token_urlsafe(15)
            lancer("smbpasswd", "-a", "-s", user, entree=f"{mdp}\n{mdp}\n")
            cred = f"{DOSSIER_CRED}/{user}.cred"
            with open(os.open(cred, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(f"username = {user}\npassword = {mdp}\ndomain = GLSI\n")
            os.chown(cred, admin.pw_uid, admin.pw_gid)
            changements.append(f"compte Samba {user} créé")
        lancer("smbpasswd", "-e", user)

        # 3. Dossier personnel (partage [homes])
        home = f"{HOMES}/{user}"
        os.makedirs(home, exist_ok=True)
        pw = pwd.getpwnam(user)
        os.chown(home, pw.pw_uid, pw.pw_gid)
        os.chmod(home, 0o700)


def appliquer_partages(matrice, effectifs):
    blocs = ["# Fichier GÉNÉRÉ par scripts/appliquer-matrice.py - ne pas modifier à la main.\n"
             "# Source : spec/matrice-droits.yaml\n"]
    for partage, p in matrice["partages"].items():
        chemin = p["chemin"]
        users = effectifs[partage]
        os.makedirs(chemin, exist_ok=True)
        os.chown(chemin, 0, 0)
        os.chmod(chemin, 0o770)

        # ACL POSIX : rwx pour l'écriture, r-x pour la lecture, rien pour les autres.
        # --set remplace toute l'ACL : un droit retiré de la matrice disparaît aussi.
        acl = ["u::rwx", "g::---", "o::---", "m::rwx"]
        for user, niveau in users.items():
            acl.append(f"u:{user}:{'rwx' if niveau == 'ecriture' else 'r-x'}")
        regles = ",".join(acl + ["d:" + a for a in acl])
        lancer("setfacl", "-R", "--set", regles, chemin)

        lecteurs = sorted(users)
        ecrivains = sorted(u for u, n in users.items() if n == "ecriture")
        bloc = [f"[{partage}]",
                f"   comment = {p.get('description', partage)}",
                f"   path = {chemin}",
                f"   valid users = {' '.join(lecteurs) if lecteurs else 'root'}",
                "   read only = yes",
                f"   write list = {' '.join(ecrivains)}",
                "   browseable = yes",
                "   inherit acls = yes",
                "   create mask = 0660",
                "   directory mask = 0770"]
        if p.get("chiffrement") == "obligatoire":
            bloc.append("   server smb encrypt = required")
        blocs.append("\n".join(bloc) + "\n")

    nouveau = "\n".join(blocs)
    ancien = open(CONF_PARTAGES).read() if os.path.exists(CONF_PARTAGES) else ""
    if nouveau != ancien:
        with open(CONF_PARTAGES, "w") as f:
            f.write(nouveau)
        changements.append(f"{CONF_PARTAGES} régénéré")
    lancer("testparm", "-s", "--suppress-prompt")       # échoue si la config est invalide
    lancer("smbcontrol", "smbd", "reload-config")


def main():
    if os.geteuid() != 0:
        sys.exit("Ce script doit être lancé en root (sudo).")
    chemin = sys.argv[1] if len(sys.argv) > 1 else MATRICE
    with open(chemin) as f:
        matrice = yaml.safe_load(f)
    verifier(matrice)
    effectifs = droits_effectifs(matrice)

    appliquer_groupes(matrice)
    appliquer_utilisateurs(matrice)
    appliquer_partages(matrice, effectifs)

    print("Matrice appliquée :", chemin)
    for partage, users in effectifs.items():
        detail = ", ".join(f"{u}={n}" for u, n in sorted(users.items())) or "personne"
        print(f"  [{partage}] {detail}")
    if changements:
        print("Changements :")
        for c in changements:
            print("  -", c)
    else:
        print("Aucun changement : tout était déjà à jour.")


if __name__ == "__main__":
    main()
