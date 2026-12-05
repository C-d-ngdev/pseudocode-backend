from fastapi.testclient import TestClient

from app.interpreter.interpreter import executer_code
from app.main import app

client = TestClient(app)

PROGRAMME = """DEBUT
  ECRIRE("Entrer votre nom !")
  LIRE(nom)
  ECRIRE("Bonjour " + nom)
FIN"""


def test_attente_de_la_premiere_saisie():
    r = executer_code(PROGRAMME, [], interactif=True)
    assert r == {"output": "Entrer votre nom !", "error": None, "awaiting_input": True}


def test_saisie_fournie_le_programme_continue_et_se_termine():
    r = executer_code(PROGRAMME, ["Awa"], interactif=True)
    # la saisie est répétée dans la sortie, comme dans un terminal
    assert r == {"output": "Entrer votre nom !\nAwa\nBonjour Awa", "error": None}


def test_deux_saisies_une_par_une():
    code = """DEBUT
      ECRIRE("Prénom ?")
      LIRE(p)
      ECRIRE("Âge ?")
      LIRE(a)
      ECRIRE(p + " : " + (a + 1))
    FIN"""
    r1 = executer_code(code, [], interactif=True)
    assert r1 == {"output": "Prénom ?", "error": None, "awaiting_input": True}

    r2 = executer_code(code, ["Awa"], interactif=True)
    assert r2 == {"output": "Prénom ?\nAwa\nÂge ?", "error": None, "awaiting_input": True}


def test_lire_dans_une_boucle_attend_a_chaque_tour():
    code = "DEBUT POUR i DE 1 A 3 FAIRE LIRE(x) ECRIRE(x) FINPOUR FIN"
    r = executer_code(code, ["a", "b"], interactif=True)
    assert r == {"output": "a\na\nb\nb", "error": None, "awaiting_input": True}


def test_rejouer_le_programme_donne_toujours_le_meme_resultat():
    premier = executer_code(PROGRAMME, ["Awa"], interactif=True)
    second = executer_code(PROGRAMME, ["Awa"], interactif=True)
    assert premier == second


def test_programme_sans_lire_se_comporte_comme_avant_en_mode_interactif():
    r = executer_code("DEBUT ECRIRE(1 + 2) FIN", [], interactif=True)
    assert r == {"output": "3", "error": None}


def test_erreur_apres_un_affichage_garde_la_sortie_en_mode_interactif():
    r = executer_code('DEBUT ECRIRE("avant") ECRIRE(1 / 0) FIN', [], interactif=True)
    assert r["output"] == "avant"
    assert "Division par zéro" in r["error"]
    assert "awaiting_input" not in r


def test_erreur_variable_apres_une_saisie():
    code = 'DEBUT LIRE(x) ECRIRE("ok") ECRIRE(y) FIN'
    r = executer_code(code, ["5"], interactif=True)
    assert r["output"] == "5\nok"
    assert "non déclarée" in r["error"]


def test_erreur_de_syntaxe_en_mode_interactif_n_a_pas_de_sortie():
    r = executer_code("DEBUT ECRIRE( FIN", [], interactif=True)
    assert r["output"] == ""
    assert "syntaxe" in r["error"].lower()


def test_mode_normal_inchange_saisie_manquante_est_une_erreur():
    r = executer_code(PROGRAMME, [])
    assert r["output"] == ""
    assert "Saisie manquante" in r["error"]
    assert "awaiting_input" not in r


def test_mode_normal_inchange_pas_de_repetition_de_la_saisie():
    r = executer_code(PROGRAMME, ["Awa"])
    assert r == {"output": "Entrer votre nom !\nBonjour Awa", "error": None}


def test_mode_normal_erreur_n_a_pas_de_sortie():
    r = executer_code('DEBUT ECRIRE("avant") ECRIRE(1 / 0) FIN', [])
    assert r["output"] == ""


def test_lire_dans_un_mot_reserve_ne_reclame_pas_de_saisie():
    r = executer_code("DEBUT LIRE(ECRIRE) FIN", [], interactif=True)
    assert "awaiting_input" not in r
    assert r["error"] is not None


def test_saisie_numerique_est_repetee_telle_quelle():
    r = executer_code("DEBUT LIRE(n) ECRIRE(n * 2) FIN", ["20"], interactif=True)
    assert r == {"output": "20\n40", "error": None}


# ---------- la route ----------

def test_route_interactive_attend_une_saisie():
    reponse = client.post("/run", json={"code": PROGRAMME, "interactive": True})
    assert reponse.status_code == 200
    assert reponse.json() == {
        "output": "Entrer votre nom !",
        "error": None,
        "awaiting_input": True,
    }


def test_route_interactive_avec_la_saisie():
    reponse = client.post(
        "/run", json={"code": PROGRAMME, "inputs": ["Awa"], "interactive": True}
    )
    assert reponse.json() == {"output": "Entrer votre nom !\nAwa\nBonjour Awa", "error": None}


def test_route_normale_ne_contient_pas_awaiting_input():
    """Le contrat historique est intact : exactement deux clés, output et error."""
    reponse = client.post("/run", json={"code": "DEBUT ECRIRE(1) FIN"})
    assert reponse.json() == {"output": "1", "error": None}


def test_route_normale_erreur_garde_les_deux_cles():
    reponse = client.post("/run", json={"code": "DEBUT ECRIRE(z) FIN"})
    corps = reponse.json()
    assert set(corps) == {"output", "error"}
    assert corps["output"] == ""


def test_route_refuse_interactive_qui_n_est_pas_un_booleen():
    reponse = client.post(
        "/run", json={"code": "DEBUT ECRIRE(1) FIN", "interactive": "peut-etre"}
    )
    assert reponse.status_code == 422


def test_documentation_decrit_le_mode_interactif():
    schema = client.get("/openapi.json").json()
    assert "interactive" in schema["components"]["schemas"]["CodeIn"]["properties"]
    assert "awaiting_input" in schema["components"]["schemas"]["ReponseRun"]["properties"]