#!/usr/bin/env python3
"""Tests automatisés SMARTTECH - à lancer sur cli-linux : sudo ./lancer-tests.sh

Vérifie DHCP, DNS, SSH par clé, ports, chaque ligne de la matrice des droits
(tests générés à partir de spec/matrice-droits.yaml lu sur srv), le refus de
l'accès invité, la sécurité SMB (SMB3, signature) et le chiffrement de [direction]
(preuve par capture tcpdump).

Les identifiants des comptes Samba ne sont jamais stockés sur cli-linux :
ils sont lus à la volée sur srv par SSH (clé d'anta) dans un dossier temporaire
(mode 700) effacé à la fin.
"""
import datetime
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

import yaml

SRV, SRV_IP = "srv.glsi.lan", "192.168.56.10"
CLI_IP, PCWIN_IP, DOMAINE = "192.168.56.50", "192.168.56.1", "glsi.lan"
IFACE = "enp0s3"
ADMIN = os.environ.get("SUDO_USER") or "anta"
MATRICE_SRV = "/opt/smarttech/spec/matrice-droits.yaml"
NIVEAU = {"aucun": 0, "lecture": 1, "ecriture": 2}

resultats = []          # (section, intitulé, ok, détail)
section = ""


# ---------------------------------------------------------------- outils
def sh(*cmd, timeout=30, entree=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=entree)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "délai dépassé"


def ssh_srv(commande):
    """Commande sur srv en SSH par clé (compte anta, jamais de mot de passe)."""
    return sh("runuser", "-u", ADMIN, "--", "ssh", "-o", "BatchMode=yes",
              "-o", "ConnectTimeout=5", f"{ADMIN}@{SRV}", commande)


def titre(t):
    global section
    section = t
    print(f"\n\033[1m== {t}\033[0m")


def verifie(intitule, ok, detail=""):
    resultats.append((section, intitule, bool(ok), detail))
    marque = "\033[32m[ OK ]\033[0m" if ok else "\033[31m[ECHEC]\033[0m"
    print(f"{marque} {intitule}" + (f"  ({detail})" if detail and not ok else ""))


def port_ouvert(hote, port):
    try:
        with socket.create_connection((hote, port), timeout=3):
            return True
    except OSError:
        return False


def dig(nom, type_="A"):
    _, out = sh("dig", "+short", f"@{SRV_IP}", nom, type_)
    return out.split()


def smb(cred, partage, commandes, *options):
    """smbclient ; renvoie (succès, sortie). Échec si code ≠ 0 ou NT_STATUS_ dans la sortie."""
    args = ["smbclient", f"//{SRV}/{partage}", "-c", commandes] + list(options)
    if cred:
        args[2:2] = ["-A", cred]
    rc, out = sh(*args)
    return rc == 0 and "NT_STATUS_" not in out, out


def statut(out):
    m = re.search(r"NT_STATUS_\w+", out)
    return m.group(0) if m else out[-80:]


# ---------------------------------------------------------------- matrice
def droits_effectifs(matrice):
    """Même règle que la matrice : droit individuel prioritaire, sinon meilleur droit des groupes."""
    res = {}
    for partage, p in matrice["partages"].items():
        d = p.get("droits", {})
        for user, u in matrice["utilisateurs"].items():
            if user in d:
                n = d[user]
            else:
                n = max((d.get(g, "aucun") for g in u.get("groupes", [])),
                        key=NIVEAU.__getitem__, default="aucun")
            res[(partage, user)] = n
    return res


# ---------------------------------------------------------------- tests
def tests_dhcp():
    titre("1. DHCP (Kea)")
    _, out = sh("ip", "-4", "-o", "addr", "show", IFACE)
    verifie(f"{IFACE} a reçu l'adresse réservée {CLI_IP}", f"inet {CLI_IP}/24" in out, out)
    verifie("l'adresse est attribuée dynamiquement (bail DHCP)", "dynamic" in out, out)
    _, out = sh("resolvectl", "dns", IFACE)
    verifie(f"DNS reçu par DHCP : {SRV_IP}", SRV_IP in out, out)
    _, out = sh("resolvectl", "domain", IFACE)
    verifie(f"domaine reçu par DHCP : {DOMAINE}", DOMAINE in out, out)
    rc, out = ssh_srv("ss -ulnH 'sport = :67'")
    adresses = {l.split()[3].rsplit(":", 1)[0] for l in out.splitlines() if l.strip()}
    verifie("Kea n'écoute que sur la carte hôte uniquement (jamais sur le pont)",
            rc == 0 and adresses == {SRV_IP}, f"écoute sur {adresses or out}")


def tests_dns():
    titre("2. DNS (zone glsi.lan)")
    for nom, ip in (("srv", SRV_IP), ("pc-win", PCWIN_IP), ("cli-linux", CLI_IP)):
        r = dig(f"{nom}.{DOMAINE}")
        verifie(f"{nom}.{DOMAINE} -> {ip}", r == [ip], " ".join(r) or "pas de réponse")
        r = sh("dig", "+short", f"@{SRV_IP}", "-x", ip)[1].split()
        verifie(f"inverse {ip} -> {nom}.{DOMAINE}.", r == [f"{nom}.{DOMAINE}."], " ".join(r) or "pas de réponse")
    for alias in ("fichiers", "bureau"):
        r = dig(f"{alias}.{DOMAINE}", "CNAME")
        verifie(f"alias {alias}.{DOMAINE} -> srv.{DOMAINE}.", r == [f"srv.{DOMAINE}."], " ".join(r) or "pas de réponse")
    try:
        ip = socket.gethostbyname(f"bureau.{DOMAINE}")
    except OSError as e:
        ip = str(e)
    verifie("le résolveur de cli-linux résout bureau.glsi.lan", ip == SRV_IP, ip)


def tests_ssh():
    titre("3. SSH par clé uniquement")
    rc, out = ssh_srv("hostname")
    verifie(f"connexion par clé {ADMIN}@{SRV}", rc == 0 and out == "srv", out)
    rc, out = sh("runuser", "-u", ADMIN, "--", "ssh", "-o", "BatchMode=yes", "-o", "PubkeyAuthentication=no",
                 "-o", "PreferredAuthentications=password,keyboard-interactive", "-o", "ConnectTimeout=5",
                 f"{ADMIN}@{SRV}", "true")
    verifie("connexion par mot de passe refusée", rc != 0 and "publickey" in out, out[-80:])
    rc, out = sh("runuser", "-u", ADMIN, "--", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
                 f"root@{SRV}", "true")
    verifie("connexion root refusée", rc != 0, out[-80:])


def tests_ports():
    titre("4. Ports et services")
    attendus = [(SRV, 22, "SSH"), (SRV, 53, "DNS"), (SRV, 445, "SMB"),
                (f"bureau.{DOMAINE}", 3389, "RDP"), (f"bureau.{DOMAINE}", 6080, "noVNC"),
                (f"pc-win.{DOMAINE}", 445, "SMB de PC-WIN")]
    for hote, port, nom in attendus:
        verifie(f"{nom} : {hote}:{port} ouvert", port_ouvert(hote, port))
    for port, nom in ((139, "NetBIOS"), (5902, "VNC brut (seulement via noVNC)")):
        verifie(f"{nom} : {SRV}:{port} fermé", not port_ouvert(SRV, port))
    try:
        code = urllib.request.urlopen(f"http://bureau.{DOMAINE}:6080/vnc.html", timeout=5).status
    except Exception as e:  # noqa: BLE001
        code = str(e)
    verifie(f"page noVNC http://bureau.{DOMAINE}:6080/vnc.html", code == 200, str(code))
    rc, out = ssh_srv("ss -tlnH 'sport = :445'")
    adresses = {l.split()[3].rsplit(":", 1)[0] for l in out.splitlines() if l.strip()}
    verifie("Samba n'écoute que sur le réseau hôte uniquement et en local",
            rc == 0 and adresses <= {SRV_IP, "127.0.0.1", "[::1]"} and SRV_IP in adresses,
            f"écoute sur {adresses or out}")


def tests_matrice(matrice, creds, tmp):
    titre("5. Matrice des droits (tests générés depuis spec/matrice-droits.yaml)")
    fichier = os.path.join(tmp, "test.txt")
    with open(fichier, "w") as f:
        f.write("test SMARTTECH\n")
    for (partage, user), niveau in droits_effectifs(matrice).items():
        cred = creds.get(user)
        if not cred:
            verifie(f"{user} : identifiants Samba disponibles", False, "relancer appliquer-matrice.py sur srv")
            continue
        lit, out_l = smb(cred, partage, "ls")
        nom = f"essai_{user}_{os.getpid()}.txt"
        ecrit, out_e = smb(cred, partage, f"lcd {tmp}; put test.txt {nom}; del {nom}")
        if niveau == "ecriture":
            verifie(f"{partage:10} {user:8} écriture : lecture OK, écriture OK", lit and ecrit,
                    statut(out_l if not lit else out_e))
        elif niveau == "lecture":
            verifie(f"{partage:10} {user:8} lecture  : lecture OK, écriture refusée", lit and not ecrit,
                    statut(out_l if not lit else out_e))
        else:
            verifie(f"{partage:10} {user:8} aucun    : accès refusé", not lit, statut(out_l))
    users = list(matrice["utilisateurs"])
    for i, user in enumerate(users):
        if user not in creds:
            continue
        ok, out = smb(creds[user], user, f"lcd {tmp}; put test.txt perso.txt; del perso.txt")
        verifie(f"homes      {user:8} écrit dans son dossier personnel", ok, statut(out))
        autre = users[(i + 1) % len(users)]
        if autre != user:
            ok, out = smb(creds[user], autre, "ls")
            verifie(f"homes      {user:8} n'accède pas au dossier de {autre}", not ok, statut(out))


def tests_invite():
    titre("6. Accès invité / anonyme refusé")
    rc, out = sh("smbclient", "-N", "-L", f"//{SRV}")
    verifie("liste des partages en anonyme refusée", rc != 0, statut(out))
    for partage in ("projets", "direction"):
        ok, out = smb(None, partage, "ls", "-N")
        verifie(f"{partage} sans identifiants refusé", not ok, statut(out))
        ok, out = smb(None, partage, "ls", "-U", "guest%")
        verifie(f"{partage} avec le compte guest refusé", not ok, statut(out))


def tests_securite(matrice, creds, tmp):
    titre("7. Sécurité SMB et chiffrement de [direction]")
    effectifs = droits_effectifs(matrice)
    dg = next((u for (p, u), n in effectifs.items() if p == "direction" and n == "ecriture" and u in creds), None)
    if not dg:
        verifie("un utilisateur a l'écriture sur direction", False)
        return
    cred = creds[dg]
    ok, out = smb(cred, "projets", "ls", "--option=client max protocol=SMB2_10")
    verifie("SMB 2.1 refusé (SMB3 minimum)", not ok, statut(out))
    for param, section_, attendu in (("server signing", "global", "mandatory"),
                                     ("server min protocol", "global", "SMB3"),
                                     ("map to guest", "global", "Never"),
                                     ("server smb encrypt", "direction", "required")):
        rc, out = ssh_srv(f"testparm -s --section-name={section_} --parameter-name='{param}' 2>/dev/null")
        valeur = {"required": "mandatory"}.get(out.strip().lower(), out.strip().lower()) if param == "server signing" else out.strip().lower()
        verifie(f"smb.conf [{section_}] {param} = {attendu}", valeur == attendu.lower(), out)

    # Preuves par tcpdump. Le client ne demande QUE la signature (pas le chiffrement) :
    #  - projets   : le contenu passe en clair, mais chaque message SMB2 est signé ;
    #  - direction : le serveur impose le chiffrement (messages "transform" 0xFD 'SMB'),
    #                le contenu n'apparaît jamais en clair.
    for partage in ("projets", "direction"):
        marqueur = f"MARQUEUR-{partage.upper()}-{os.getpid()}-{int(time.time())}"
        with open(os.path.join(tmp, "marqueur.txt"), "w") as f:
            f.write(marqueur * 20 + "\n")
        pcap = os.path.join(tmp, f"{partage}.pcap")
        cap = subprocess.Popen(["tcpdump", "-i", IFACE, "-U", "-s0", "-w", pcap,
                                "host", SRV_IP, "and", "tcp", "port", "445"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        ok, out = smb(cred, partage, f"lcd {tmp}; put marqueur.txt m.txt; get m.txt m2.txt; del m.txt",
                      "--client-protection=sign")
        time.sleep(1.5)
        cap.terminate()
        cap.wait()
        contenu = open(pcap, "rb").read() if os.path.exists(pcap) else b""
        visible = marqueur.encode() in contenu
        a = analyse_smb(contenu)
        if os.environ.get("GARDER_PCAP"):
            shutil.copy(pcap, f"/root/{partage}.pcap")
        if partage == "projets":
            verifie(f"tcpdump projets : contenu lisible en clair (témoin non chiffré)", ok and visible,
                    statut(out) if not ok else "marqueur absent")
            verifie(f"tcpdump projets : {a['signes']} messages SMB2 signés, {a['non_signes']} non signés",
                    a["signes"] > 0 and a["non_signes"] == 0, str(a))
        else:
            verifie(f"tcpdump direction : chiffrement imposé par le serveur ({a['chiffres']} messages chiffrés)",
                    ok and a["chiffres"] > 0 and a["fichiers_en_clair"] == 0, statut(out) if not ok else str(a))
            verifie("tcpdump direction : contenu du fichier illisible", ok and not visible,
                    "marqueur visible en clair !" if visible else statut(out))


# CREATE, CLOSE, READ, WRITE, QUERY_DIRECTORY, QUERY_INFO, SET_INFO
OPERATIONS_FICHIERS = {0x05, 0x06, 0x08, 0x09, 0x0E, 0x10, 0x11}


def analyse_smb(pcap):
    """Compte les messages SMB2 d'une capture pcap (sans outil externe).
    0xFE 'SMB' = message en clair (drapeau 0x8 = signé) ; 0xFD 'SMB' = message chiffré.
    Sur direction, seuls NEGOTIATE, SESSION_SETUP, TREE_CONNECT (et l'IOCTL de référence DFS
    sur IPC$) passent en clair, signés ; toute opération sur les fichiers doit être chiffrée."""
    stats = {"signes": 0, "non_signes": 0, "chiffres": 0, "fichiers_en_clair": 0}
    if len(pcap) < 24:
        return stats
    pos = 24
    while pos + 16 <= len(pcap):
        incl = int.from_bytes(pcap[pos + 8:pos + 12], "little")
        trame = pcap[pos + 16:pos + 16 + incl]
        pos += 16 + incl
        if len(trame) < 34 or trame[12:14] != b"\x08\x00" or trame[23] != 6:
            continue
        ip_len = (trame[14] & 0x0F) * 4
        tcp = trame[14 + ip_len:]
        donnees = tcp[(tcp[12] >> 4) * 4:]
        stats["chiffres"] += donnees.count(b"\xfdSMB")
        i = donnees.find(b"\xfeSMB")
        while i != -1 and i + 20 <= len(donnees):
            commande = int.from_bytes(donnees[i + 12:i + 14], "little")
            drapeaux = int.from_bytes(donnees[i + 16:i + 20], "little")
            statut_ = donnees[i + 8:i + 12]
            asynchrone = drapeaux & 0x2 or statut_ == b"\x03\x01\x00\x00"   # STATUS_PENDING
            if commande >= 3 and not asynchrone:          # après NEGOTIATE / SESSION_SETUP / LOGOFF
                stats["signes" if drapeaux & 0x8 else "non_signes"] += 1
            if commande in OPERATIONS_FICHIERS:
                stats["fichiers_en_clair"] += 1
            i = donnees.find(b"\xfeSMB", i + 4)
    return stats


def tests_pcwin():
    titre("8. Partage Direction de PC-WIN monté sur cli-linux")
    _, out = sh("ls", "/mnt/direction")              # déclenche l'automontage
    _, src = sh("findmnt", "-n", "-t", "cifs", "-o", "SOURCE,OPTIONS", "/mnt/direction")
    verifie("/mnt/direction monté depuis //pc-win.glsi.lan/Direction",
            src.startswith("//pc-win.glsi.lan/Direction"), src or out)
    verifie("montage en SMB 3.1.1 chiffré (seal)", "vers=3.1.1" in src and "seal" in src, src)
    rc, out = sh("stat", "-c", "%a %U", "/root/.smarttech/pcwin-direction.cred")
    verifie("identifiants protégés (fichier root, mode 600)", out == "600 root", out)
    essai = f"/mnt/direction/test-cli-linux-{os.getpid()}.txt"
    try:
        with open(essai, "w") as f:
            f.write("test\n")
        os.remove(essai)
        ok = True
    except OSError as e:
        ok, out = False, str(e)
    verifie("écriture puis suppression d'un fichier sur Direction", ok, out)
    rc, out = sh("grep", "-c", "pc-win.glsi.lan/Direction", "/etc/fstab")
    verifie("montage permanent déclaré dans /etc/fstab", out.strip() == "1", out)


# ---------------------------------------------------------------- principal
def main():
    if os.geteuid() != 0:
        sys.exit("Lancer avec sudo : sudo ./lancer-tests.sh")
    debut = datetime.datetime.now()
    print(f"Tests SMARTTECH depuis {socket.gethostname()} - {debut:%d/%m/%Y %H:%M:%S}")

    rc, texte = ssh_srv(f"cat {MATRICE_SRV}")
    if rc != 0:
        sys.exit(f"Impossible de lire la matrice sur srv : {texte}")
    matrice = yaml.safe_load(texte)

    tmp = tempfile.mkdtemp(prefix="smarttech-")
    os.chmod(tmp, 0o700)
    creds = {}
    try:
        for user in matrice["utilisateurs"]:
            rc, c = ssh_srv(f"cat ~/.smarttech/{user}.cred")
            if rc == 0:
                chemin = os.path.join(tmp, f"{user}.cred")
                with open(os.open(chemin, os.O_WRONLY | os.O_CREAT, 0o600), "w") as f:
                    f.write(c + "\n")
                creds[user] = chemin

        tests_dhcp()
        tests_dns()
        tests_ssh()
        tests_ports()
        tests_matrice(matrice, creds, tmp)
        tests_invite()
        tests_securite(matrice, creds, tmp)
        tests_pcwin()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)       # efface identifiants et captures

    ok = sum(r[2] for r in resultats)
    total = len(resultats)
    duree = (datetime.datetime.now() - debut).seconds
    couleur = "\033[32m" if ok == total else "\033[31m"
    print(f"\n{couleur}\033[1mRésultat : {ok}/{total} tests réussis ({duree} s)\033[0m")

    # Rapport de tests (sans aucun mot de passe)
    rapport = f"/root/rapport-tests-{debut:%Y%m%d-%H%M%S}.md"
    with open(rapport, "w") as f:
        f.write(f"# Rapport de tests SMARTTECH\n\nDate : {debut:%d/%m/%Y %H:%M:%S} - machine : "
                f"{socket.gethostname()} - résultat : **{ok}/{total}**\n\n")
        sec = None
        for s, intitule, r, detail in resultats:
            if s != sec:
                f.write(f"\n## {s}\n\n| Test | Résultat |\n|---|---|\n")
                sec = s
            f.write(f"| {intitule.replace('|', '/')} | {'OK' if r else 'ÉCHEC : ' + detail.replace('|', '/')} |\n")
    print(f"Rapport : {rapport}")
    sys.exit(0 if ok == total else 1)


if __name__ == "__main__":
    main()
