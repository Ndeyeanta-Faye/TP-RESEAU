#!/bin/bash
# Lance TOUS les tests SMARTTECH depuis cli-linux, en une seule commande :
#   ./lancer-tests.sh        (demande le mot de passe sudo si besoin)
[ "$(id -u)" -eq 0 ] || exec sudo "$0" "$@"
cd "$(dirname "$(readlink -f "$0")")" || exit 1
exec python3 tests_smarttech.py "$@"
