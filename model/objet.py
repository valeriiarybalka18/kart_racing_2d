import random
from constants import OBJET_POIDS,CHAMPIGNON_BOOST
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
    super().__init("Champignon")
    def utiliser(self, voiture, modele):
        voiture.apply_boost(CHAMPIGNON_BOOST)

class