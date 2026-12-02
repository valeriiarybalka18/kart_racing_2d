import random
from constants import OBJET_POIDS,CHAMPIGNON_BOOST,CHAMPIGNON_DUREE,ETOILE_DUREE,CAR_WIDTH,BANANE_RAYON,HUILE_RAYON,BOMBE_RAYON,CARAPACE_RAYON
from model.entites import BananePosee,HuilePosee,BombePosee,CarapaceVerteLancee,CarapaceBleueLancee
def choix_objet():
    liste_objets=list(OBJET_POIDS.keys())
    liste_poids=list(OBJET_POIDS.values())
    return random.choices(liste_objets,liste_poids)[0]

class Objet:
    def __init__(self,nom:str):
        self.nom=nom

    def utiliser(self,voiture,modele):
        pass

class Champignon(Objet):
    def __init__(self):
        super().__init__("Champignon")
    def utiliser(self, voiture, modele):
        voiture.apply_boost(CHAMPIGNON_BOOST)
        voiture.start_boost(CHAMPIGNON_DUREE)

def derriere(voiture,rayon):
    """point juste derriere la voiture, pour poser un piege"""
    return voiture.position-voiture.forward*(CAR_WIDTH/2+rayon+4)

def devant(voiture,rayon):
    """point juste devant la voiture, pour lancer un projectile"""
    return voiture.position+voiture.forward*(CAR_WIDTH/2+rayon+4)

class Etoile(Objet):
    def __init__(self):
        super().__init__("Etoile")
    def utiliser(self, voiture, modele):
        voiture.activate_star(ETOILE_DUREE)

class Banane(Objet):
    def __init__(self):
        super().__init__("Banane")
    def utiliser(self, voiture, modele):
        modele.ajouter_entite(BananePosee(derriere(voiture,BANANE_RAYON),voiture))

class Huile(Objet):
    def __init__(self):
        super().__init__("Huile")
    def utiliser(self, voiture, modele):
        modele.ajouter_entite(HuilePosee(derriere(voiture,HUILE_RAYON),voiture))

class Bombe(Objet):
    def __init__(self):
        super().__init__("Bombe")
    def utiliser(self, voiture, modele):
        modele.ajouter_entite(BombePosee(derriere(voiture,BOMBE_RAYON),voiture))

class CarapaceVerte(Objet):
    def __init__(self):
        super().__init__("Carapace verte")
    def utiliser(self, voiture, modele):
        modele.ajouter_entite(CarapaceVerteLancee(devant(voiture,CARAPACE_RAYON),voiture.forward,voiture))

class CarapaceBleue(Objet):
    def __init__(self):
        super().__init__("Carapace bleue")
    def utiliser(self, voiture, modele):
        modele.ajouter_entite(CarapaceBleueLancee(devant(voiture,CARAPACE_RAYON),voiture))

#nom (cle de OBJET_POIDS) -> classe de l'objet
OBJETS={"Champignon":Champignon,"Banane":Banane,"Bombe":Bombe,"Etoile":Etoile,
        "Carapace bleue":CarapaceBleue,"Carapace verte":CarapaceVerte,"Huile":Huile}

def tirer_objet(nb_voitures=2):
    """objet donne par une boite ; seul sur la piste, pas de carapace bleue (aucune cible)"""
    nom=choix_objet()
    while nb_voitures<2 and nom=="Carapace bleue":
        nom=choix_objet()
    return OBJETS[nom]()
