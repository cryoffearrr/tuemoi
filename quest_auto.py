#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quest Auto-Completion Selfbot — Version Python autonome.
Le token est défini directement dans le code. Aucun autre fichier nécessaire.
"""


def auto_quest():
    import os
    import re
    import json
    import time
    import uuid
    import random
    import base64
    from datetime import datetime
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError
    from urllib.parse import urlencode, urlparse, parse_qs

    print("Entrain de faire les quêtes...")

    # ---------- TOKEN (à remplacer) ----------
    TOKEN = "ICI_TON_TOKEN"

    # ---------- CONSTANTES ----------
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) discord/1.0.9236 Chrome/138.0.7204.251 "
        "Electron/37.6.0 Safari/537.36"
    )
    ANDROID_USER_AGENT = "Discord-Android/316011;RNA"
    BUILD_NUMBER = 539951

    def _uuid():
        return str(uuid.uuid4())

    def proprietes_desktop():
        return {
            "os": "Windows",
            "browser": "Discord Client",
            "release_channel": "stable",
            "client_version": "1.0.9236",
            "os_version": "10.0.19045",
            "os_arch": "x64",
            "app_arch": "x64",
            "system_locale": "en-US",
            "has_client_mods": False,
            "client_launch_id": _uuid(),
            "browser_user_agent": USER_AGENT,
            "browser_version": "37.6.0",
            "os_sdk_version": "19045",
            "client_build_number": BUILD_NUMBER,
            "native_build_number": 81687,
            "client_event_source": None,
            "launch_signature": _uuid(),
            "client_heartbeat_session_id": _uuid(),
            "client_app_state": "focused",
        }

    def proprietes_android():
        return {
            "os": "Android",
            "browser": "Discord Android",
            "device": "b0q",
            "system_locale": "en-US",
            "has_client_mods": False,
            "client_version": "316.11 - rn",
            "release_channel": "googleRelease",
            "device_vendor_id": _uuid(),
            "design_id": 2,
            "browser_user_agent": "",
            "browser_version": "",
            "os_version": "28",
            "client_build_number": 5169,
            "client_event_source": None,
            "client_launch_id": _uuid(),
            "launch_signature": "1771754995045142953",
            "client_app_state": "active",
            "client_heartbeat_session_id": _uuid(),
        }

    def super_properties(proprietes):
        return base64.b64encode(json.dumps(proprietes).encode()).decode()

    # ---------- OUTILS ----------
    def iso_vers_epoch(iso):
        if not iso:
            return 0
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return int(dt.timestamp())

    def en_tetes_desktop(avec_proprietes=True, avec_origine=True):
        entetes = {
            "accept-language": "vi",
            "User-Agent": USER_AGENT,
            "pragma": "no-cache",
            "priority": "u=1, i",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
        }
        if avec_origine:
            entetes["origin"] = "https://discord.com"
            entetes["referer"] = "https://discord.com/channels/@me"
        if avec_proprietes:
            entetes["x-super-properties"] = super_properties(proprietes_desktop())
        return entetes

    def en_tetes_auth(est_android=False, corps=None):
        entetes = en_tetes_desktop(True, True)
        entetes.update(
            {
                "Authorization": TOKEN,
                "accept-language": "en-US",
                "x-debug-options": "bugReporterEnabled",
                "x-discord-locale": "en-US",
                "x-discord-timezone": "Asia/Saigon",
            }
        )
        if est_android:
            entetes["User-Agent"] = ANDROID_USER_AGENT
            entetes["x-super-properties"] = super_properties(proprietes_android())
            entetes["AndroidRequest"] = "true"
        if corps:
            entetes["Content-Type"] = "application/json"
        return entetes

    def _decoder(brut):
        try:
            return json.loads(brut)
        except Exception:
            return brut.decode("utf-8", "ignore")

    def http(methode, chemin, corps=None, entetes=None, url_base="https://discord.com"):
        url = url_base.rstrip("/") + ("/" + chemin.lstrip("/") if chemin else "")
        donnees = None
        if corps is not None:
            donnees = json.dumps(corps).encode("utf-8")
        requete = Request(url, data=donnees, headers=entetes or {}, method=methode)
        try:
            with urlopen(requete, timeout=30) as rep:
                return rep.status, _decoder(rep.read())
        except HTTPError as e:
            try:
                return e.code, _decoder(e.read())
            except Exception:
                return e.code, {}

    # ---------- QUÊTES : RÉCUPÉRATION ----------
    def recuperer_quete_env():
        status, donnees = http("GET", "/api/v10/quests/@me", entetes=en_tetes_auth())
        if status != 200:
            print(f"  [Erreur] Impossible de récupérer les quêtes ({status}).")
            return None
        return donnees

    def quete_valide(quete):
        config = quete.get("config") or {}
        if iso_vers_epoch(config.get("expires_at")) < time.time():
            return False
        statut = quete.get("user_status") or {}
        return not statut.get("completed_at")

    # ---------- QUÊTES : INSCRIPTION ----------
    def inscrire_quete(quete, est_android=False):
        chemin = f"/api/v10/quests/{quete['id']}/enroll"
        corps = {
            "location": 12 if est_android else 11,
            "is_targeted": False,
            "metadata_sealed": None,
            "traffic_metadata_raw": quete.get("traffic_metadata_raw"),
            "traffic_metadata_sealed": quete.get("traffic_metadata_sealed"),
        }
        entetes = en_tetes_auth(est_android=est_android, corps=True)
        status, donnees = http("POST", chemin, corps, entetes)
        if 200 <= status < 300:
            quete["user_status"] = donnees
            return True
        return False

    # ---------- QUÊTES : WATCH_VIDEO ----------
    def quete_video(quete, secondes_necessaires, secondes_faites):
        max_futur, vitesse, intervalle = 10, 7, 7
        inscrit = iso_vers_epoch((quete.get("user_status") or {}).get("enrolled_at"))
        terminee = False

        while True:
            max_allowed = int(time.time() - inscrit) + max_futur
            diff = max_allowed - secondes_faites
            horodatage = secondes_faites + vitesse
            if diff >= vitesse:
                status, donnees = http(
                    "POST",
                    f"/api/v10/quests/{quete['id']}/video-progress",
                    {"timestamp": min(secondes_necessaires, horodatage + random.random())},
                    en_tetes_auth(corps=True),
                )
                terminee = (donnees or {}).get("completed_at") is not None
                secondes_faites = min(secondes_necessaires, horodatage)
            if horodatage >= secondes_necessaires:
                break
            time.sleep(intervalle)

        if not terminee:
            http(
                "POST",
                f"/api/v10/quests/{quete['id']}/video-progress",
                {"timestamp": secondes_necessaires},
                en_tetes_auth(corps=True),
            )

    # ---------- QUÊTES : PLAY ON PLATEFORME ----------
    def _progression(quete, nom_tache):
        statut = quete.get("user_status") or {}
        return (statut.get("progress") or {}).get(nom_tache, {}).get("value", 0)

    def quete_jeu(quete, secondes_necessaires, nom_tache):
        intervalle = 20
        app_id = quete["config"]["application"]["id"]

        while True:
            progression = _progression(quete, nom_tache)
            status, donnees = http(
                "POST",
                f"/api/v10/quests/{quete['id']}/heartbeat",
                {"application_id": app_id, "terminal": False},
                en_tetes_auth(corps=True),
            )
            quete["user_status"] = donnees
            if (donnees or {}).get("completed_at"):
                break
            print(
                f"  En attente... ~{max(0, (secondes_necessaires - progression) // 60)} min restantes."
            )
            time.sleep(intervalle)

        http(
            "POST",
            f"/api/v10/quests/{quete['id']}/heartbeat",
            {"application_id": app_id, "terminal": True},
            en_tetes_auth(corps=True),
        )

    # ---------- QUÊTES : PLAY_ACTIVITY ----------
    def quete_activite(quete, secondes_necessaires, nom_tache):
        intervalle = 20
        cle_flux = "call:1:1"

        while True:
            progression = _progression(quete, nom_tache)
            status, donnees = http(
                "POST",
                f"/api/v10/quests/{quete['id']}/heartbeat",
                {"stream_key": cle_flux, "terminal": False},
                en_tetes_auth(corps=True),
            )
            quete["user_status"] = donnees
            if (donnees or {}).get("completed_at"):
                break
            print(
                f"  En attente... ~{max(0, (secondes_necessaires - progression) // 60)} min restantes."
            )
            time.sleep(intervalle)

        http(
            "POST",
            f"/api/v10/quests/{quete['id']}/heartbeat",
            {"stream_key": cle_flux, "terminal": True},
            en_tetes_auth(corps=True),
        )

    # ---------- QUÊTES : ACHIEVEMENT_IN_ACTIVITY ----------
    def discordsays_autoriser(app_id, code):
        entetes = en_tetes_desktop(False, False)
        entetes["Content-Type"] = "application/json"
        status, donnees = http(
            "POST",
            "/.proxy/acf/authorize",
            {"code": code},
            entetes,
            url_base=f"https://{app_id}.discordsays.com",
        )
        return (donnees or {}).get("token")

    def discordsays_progression(app_id, token, cible):
        entetes = en_tetes_desktop(False, False)
        entetes["Content-Type"] = "application/json"
        entetes["x-auth-token"] = token
        status, donnees = http(
            "POST",
            "/.proxy/acf/quest/progress",
            {"progress": cible},
            entetes,
            url_base=f"https://{app_id}.discordsays.com",
        )
        return 200 <= status < 300

    def quete_succes_activite(quete):
        config = quete["config"]
        app_id = config["application"]["id"]
        cible = config["task_config_v2"]["tasks"]["ACHIEVEMENT_IN_ACTIVITY"]["target"]

        params = urlencode(
            {
                "response_type": "code",
                "client_id": app_id,
                "scope": "identify applications.commands applications.entitlements",
                "state": "",
            }
        )
        corps = {
            "permissions": "0",
            "authorize": True,
            "integration_type": 1,
            "location_context": {
                "guild_id": "10000",
                "channel_id": "10000",
                "channel_type": 10000,
            },
        }
        status, donnees = http(
            "POST", f"/api/v10/oauth2/authorize?{params}", corps, en_tetes_auth(corps=True)
        )
        location = (donnees or {}).get("location")
        if not location:
            return
        code = parse_qs(urlparse(location).query).get("code", [None])[0]
        if not code:
            return

        token = discordsays_autoriser(app_id, code)
        if not token:
            return

        discordsays_progression(app_id, token, cible)
        try:
            status, donnees = http("GET", "/api/v10/oauth2/tokens", entetes=en_tetes_auth())
            for token in donnees or []:
                if (token.get("application") or {}).get("id") == app_id:
                    http(
                        "DELETE",
                        f"/api/v10/oauth2/tokens/{token['id']}",
                        entetes=en_tetes_auth(),
                    )
                    break
        except Exception:
            pass

    # ---------- RÉCOMPENSES (CLAIM, sans captcha) ----------
    def recuperer_recompense(quete):
        config = quete["config"]
        corps = {
            "platform": config["rewards_config"]["platforms"][0],
            "location": 11,
            "is_targeted": False,
            "metadata_raw": None,
            "metadata_sealed": None,
            "traffic_metadata_raw": quete.get("traffic_metadata_raw"),
            "traffic_metadata_sealed": quete.get("traffic_metadata_sealed"),
        }
        status, donnees = http(
            "POST",
            f"/api/v10/quests/{quete['id']}/claim-reward",
            corps,
            en_tetes_auth(corps=True),
        )
        if 200 <= status < 300:
            quete["user_status"] = donnees
        elif (donnees or {}).get("captcha_key"):
            print("  Captcha requis pour récupérer les récompenses, ignoré.")

    # ---------- BUILD NUMBER ----------
    def maj_build_number():
        nonlocal BUILD_NUMBER
        try:
            status, html = http("GET", "/app", None, {"User-Agent": USER_AGENT})
            if not isinstance(html, str):
                return
            scripts = re.findall(r"/assets/web\.([a-f0-9]+)\.js", html)
            for script in scripts[:5]:
                status, js = http(
                    "GET", f"/assets/web.{script}.js", None, {"User-Agent": USER_AGENT}
                )
                if not isinstance(js, str):
                    continue
                match = re.search(r'buildNumber["\s:]+["\s]*(\d{5,7})', js)
                if match:
                    BUILD_NUMBER = int(match.group(1))
                    return
        except Exception:
            pass

    # ---------- TRAITEMENT D'UNE QUÊTE ----------
    def traiter_quete(quete):
        config = quete["config"]
        nom = config["messages"]["quest_name"]
        taches = (config.get("task_config_v2") or {}).get("tasks") or {}
        est_android = "WATCH_VIDEO_ON_MOBILE" in taches and "WATCH_VIDEO" not in taches

        statut = quete.get("user_status") or {}
        if not statut.get("enrolled_at"):
            if not inscrire_quete(quete, est_android):
                print(f"  Échec de l'inscription à \"{nom}\".")
                return

        ordre = [
            "WATCH_VIDEO",
            "PLAY_ON_DESKTOP",
            "PLAY_ON_XBOX",
            "PLAY_ON_PLAYSTATION",
            "STREAM_ON_DESKTOP",
            "PLAY_ACTIVITY",
            "WATCH_VIDEO_ON_MOBILE",
            "ACHIEVEMENT_IN_ACTIVITY",
        ]
        nom_tache = next((t for t in ordre if t in taches), None)
        if not nom_tache:
            return

        secondes_necessaires = taches[nom_tache]["target"]

        if nom_tache in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
            quete_video(quete, secondes_necessaires, _progression(quete, nom_tache))
        elif nom_tache in ("PLAY_ON_DESKTOP", "PLAY_ON_XBOX", "PLAY_ON_PLAYSTATION"):
            quete_jeu(quete, secondes_necessaires, nom_tache)
        elif nom_tache == "PLAY_ACTIVITY":
            quete_activite(quete, secondes_necessaires, nom_tache)
        elif nom_tache == "ACHIEVEMENT_IN_ACTIVITY":
            quete_succes_activite(quete)
        elif nom_tache == "STREAM_ON_DESKTOP":
            return

        recuperer_recompense(quete)

    # ============================================================
    # DÉROULEMENT
    # ============================================================
    if not TOKEN or TOKEN == "ICI_TON_TOKEN":
        print("[!] Mets ton token Discord dans la variable TOKEN en haut du script.")
        input("Appuie sur Entrée pour fermer...")
        return

    maj_build_number()

    donnees = recuperer_quete_env()
    if not donnees:
        input("Appuie sur Entrée pour fermer...")
        return

    if donnees.get("quest_enrollment_blocked_until"):
        print(f"  Inscription bloquée jusqu'à {donnees['quest_enrollment_blocked_until']}.")
        input("Appuie sur Entrée pour fermer...")
        return

    quetes = [q for q in donnees.get("quests", []) if quete_valide(q)]
    if not quetes:
        print("  Aucune quête disponible.")
        input("Appuie sur Entrée pour fermer...")
        return

    for quete in quetes:
        try:
            traiter_quete(quete)
            print(f"  Quête \"{quete['config']['messages']['quest_name']}\" terminée !")
        except Exception as e:
            print(f"  [Erreur] {e}")

    print("Toutes les quêtes sont terminées.")
    input("Appuie sur Entrée pour fermer...")


if __name__ == "__main__":
    auto_quest()
