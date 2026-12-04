import pytest

from app.interpreter.interpreter import executer_code


def sortie(code):
    return executer_code(code)["output"]


def erreur(code):
    return executer_code(code)["error"]


def affiche(expression):
    """Exécute DEBUT ECRIRE(expression) FIN et renvoie la sortie."""
    return sortie(f"DEBUT ECRIRE({expression}) FIN")


# ---------- Assemblage de base ----------

def test_texte_et_nombre():
    assert affiche('"Total : " & 5') == "Total : 5"


def test_nombre_et_texte():
    assert affiche('5 & " euros"') == "5 euros"


def test_deux_nombres_donnent_un_texte():
    assert affiche("1 & 2") == "12"


def test_deux_textes():
    assert affiche('"a" & "b"') == "ab"


def test_chaine_de_plusieurs_elements():
    assert affiche('"a" & 1 & "b" & 2') == "a1b2"


def test_sans_espaces_autour_du_signe():
    assert affiche('"a"&1') == "a1"


def test_le_signe_dans_un_texte_est_un_simple_caractere():
    assert affiche('"a & b"') == "a & b"


# ---------- Réels : même affichage que ECRIRE ----------

def test_reel_garde_son_point_zero():
    assert affiche('"Prix : " & 5.0') == "Prix : 5.0"


def test_division_donne_un_reel():
    assert affiche('"Reste : " & 7 / 2') == "Reste : 3.5"
    assert affiche('"x" & 10 / 2') == "x5.0"


def test_reel_arrondi_comme_a_l_affichage():
    assert affiche('"Somme : " & 0.1 + 0.2') == "Somme : 0.3"


def test_nombre_negatif():
    assert affiche('"x = " & -3') == "x = -3"
    assert affiche('"x" & -3 + 1') == "x-2"


# ---------- Priorité : & est moins prioritaire que + - * / ----------

def test_addition_calculee_avant_l_assemblage():
    assert affiche('"Somme : " & 1 + 2') == "Somme : 3"
    assert affiche('1 + 2 & " points"') == "3 points"
    assert affiche('1 & 2 + 1') == "13"


def test_multiplication_calculee_avant_l_assemblage():
    assert affiche('"a" & 2 * 3') == "a6"


def test_parentheses():
    assert affiche('"a" & (1 + 2)') == "a3"
    assert affiche('("a" & 1) & "b"') == "a1b"


# ---------- Variables, affectations, conditions, boucles ----------

def test_dans_une_affectation():
    code = """DEBUT
  n <- 3
  msg <- "Il y a " & n & " éléments"
  ECRIRE(msg)
FIN"""
    assert sortie(code) == "Il y a 3 éléments"


def test_dans_une_boucle():
    code = 'DEBUT POUR i DE 1 A 3 FAIRE ECRIRE("Ligne " & i) FINPOUR FIN'
    assert sortie(code) == "Ligne 1\nLigne 2\nLigne 3"


def test_dans_une_comparaison():
    code = 'DEBUT SI "a" & 1 == "a1" ALORS ECRIRE("égal") FINSI FIN'
    assert sortie(code) == "égal"


def test_le_resultat_est_un_texte_donc_pas_comparable_a_un_nombre():
    code = 'DEBUT SI "n" & 1 == 1 ALORS ECRIRE("égal") FINSI FIN'
    assert erreur(code) == "Comparaison impossible : « == » entre un texte et un nombre"


def test_le_resultat_est_un_texte_donc_pas_additionnable():
    assert erreur('DEBUT ECRIRE(("a" & 1) + 1) FIN') == (
        "Opération impossible : « + » entre un texte et un nombre"
    )


# ---------- Le signe + reste strict ----------

def test_plus_refuse_toujours_texte_et_nombre():
    assert erreur('DEBUT ECRIRE("Total : " + 5) FIN') == (
        "Opération impossible : « + » entre un texte et un nombre"
    )


# ---------- Erreurs ----------

def test_variable_non_declaree():
    assert erreur('DEBUT ECRIRE("a" & z) FIN') == "Variable z non déclarée"


def test_division_par_zero_dans_un_element():
    assert erreur('DEBUT ECRIRE("a" & 1 / 0) FIN') == "Division par zéro"


@pytest.mark.parametrize(
    "expression",
    ['"a" &', '& "a"', '"a" & & "b"'],
)
def test_syntaxe_incorrecte(expression):
    assert "syntaxe" in erreur(f"DEBUT ECRIRE({expression}) FIN")


# ---------- Non-régression : sans & rien ne change ----------

def test_les_calculs_restent_des_nombres():
    assert affiche("(1 + 2) * 2") == "6"
    assert sortie("DEBUT x <- 4 ECRIRE(x * 2) FIN") == "8"
    assert affiche("2 + 3 * 4") == "14"


# ---------- Avec LIRE ----------

def test_avec_des_saisies():
    code = 'DEBUT LIRE(nom) LIRE(age) ECRIRE(nom & " a " & age & " ans") FIN'
    resultat = executer_code(code, ["Awa", "17"])
    assert resultat == {"output": "Awa a 17 ans", "error": None}