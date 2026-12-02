import pygame
class Terrain:
    """definir nos differents types de terrains"""
    def __init__(self,sol:str):
        self.sol=sol

    def determination_grip(self):#pour determiner le frottement en drift
        if self.sol == "Asphalte":
            return 1.4
        elif self.sol == "Herbe":
            return 0.9
        elif self.sol == "Terre":
            return 0.5
        elif self.sol == "Glace":
            return 0.05
        elif self.sol=="Vide":
            return 0
        elif self.sol=="Mur":
            return 0
        elif self.sol=="Ligne":
            return 1.4
        elif self.sol=="Sable":
            return 0.8
        elif self.sol=="Boue":
            return 1.2
        elif self.sol=="Boost":
            return 1.4
        else:
            raise ValueError(f"y'a une erreur dans le nom de sol a {self.sol}")
    def determination_traction(self):#pour determiner la traction en general
        if self.sol == "Asphalte":
            return 1
        elif self.sol == "Herbe":
            return 0.7
        elif self.sol == "Terre":
            return 0.7
        elif self.sol == "Glace":
            return 0.3
        elif self.sol=="Vide":
            return 0
        elif self.sol=="Mur":
            return 0
        elif self.sol=="Ligne":
            return 1
        elif self.sol=="Sable":
            return 0.5
        elif self.sol=="Boue":
            return 0.35
        elif self.sol=="Boost":
            return 1
        else:
            raise ValueError(f"y'a une erreur dans le nom de sol a {self.sol}")
    def determination_seuil(self):#pour determiner le seuil de decrochage
        if self.sol == "Asphalte":
            return 1
        elif self.sol == "Herbe":
            return 0.7
        elif self.sol == "Terre":
            return 0.5
        elif self.sol == "Glace":
            return 0.1
        elif self.sol=="Vide":
            return 0
        elif self.sol=="Mur":
            return 0
        elif self.sol=="Ligne":
            return 1
        elif self.sol=="Sable":
            return 0.45
        elif self.sol=="Boue":
            return 0.4
        elif self.sol=="Boost":
            return 1
        else:
            raise ValueError(f"y'a une erreur dans le nom de sol a {self.sol}")
    def est_vide(self):
        return (self.sol=="Vide")

    def est_mur(self):
        return self.sol=="Mur"

    def est_boost(self):
        return self.sol=="Boost"


    @property
    def traction(self) ->float:
        return self.determination_traction()

    @property
    def grip_threshold(self) -> float:
        return self.determination_seuil()

    @property
    def drift_friction(self):
        return self.determination_grip()

    @property
    def is_void(self) -> bool:
        return self.est_vide()
    @property
    def is_wall(self) -> bool:
        return self.est_mur()
    @property
    def is_boost(self) -> bool:
        return self.est_boost()
