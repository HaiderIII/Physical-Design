"""Leçon 1 : une droite qui devine la marge d'une puce à partir de son horloge.

Lancer :  .venv-torch/bin/python predictor/lecon1.py
Il y a trois trous à remplir, marqués « À TOI ». Le programme vérifie chacun et dit ce qui ne va pas.
L'explication est dans predictor/lecon1.md.
"""
import csv
from pathlib import Path

import torch

ICI = Path(__file__).parent


def deviner(horloge, w, b):
    """La marge devinée. horloge est un tenseur : la même formule s'applique à toutes les puces d'un coup."""
    # À TOI, trou 1 : une droite. Remplace None par la formule avec w, horloge et b.
    return None


def erreur(devinee, vraie):
    """Un seul nombre : à quel point on se trompe, en moyenne."""
    # À TOI, trou 2 : la moyenne des écarts au carré. Pour un tenseur x : x ** 2 et x.mean()
    return None


def apprendre(horloge, vraie, tours=3000, pas=0.05):
    """Part d'une droite plate, puis la corrige un peu à chaque tour."""
    w = torch.tensor(0.0, requires_grad=True)  # requires_grad : PyTorch note tous les calculs faits avec w
    b = torch.tensor(0.0, requires_grad=True)
    for tour in range(tours):
        e = erreur(deviner(horloge, w, b), vraie)
        # À TOI, trou 3, ligne 1 : demander les gradients, avec e.backward()

        with torch.no_grad():  # ici on corrige w et b : PyTorch ne doit pas noter ce calcul
            # À TOI, trou 3, lignes 2 et 3 : w -= pas * (le gradient de w, qui s'appelle w.grad), puis pareil pour b
            pass
        if w.grad is not None:  # les gradients s'additionnent d'un tour à l'autre : on les remet à zéro
            w.grad.zero_()
            b.grad.zero_()
        if tour in (0, 9, 99, 999, tours - 1):
            print(f"  tour {tour + 1:5} : erreur {e.item():.4f}   droite : marge = {w.item():+.3f} x horloge {b.item():+.3f}")
    return w.detach(), b.detach()


# ---------------------------------------------------------------- à partir d'ici, rien à changer

def lire(partie):
    with open(ICI / "gcd.csv") as fichier:
        puces = [p for p in csv.DictReader(fichier) if p["part"] == partie]
    return torch.tensor([float(p["clock_ns"]) for p in puces]), torch.tensor([float(p["slack_ns"]) for p in puces])


def verifier():
    h, w, b = torch.tensor([1.0, 2.0]), torch.tensor(3.0, requires_grad=True), torch.tensor(-1.0, requires_grad=True)
    d = deviner(h, w, b)
    if d is None:
        return "Trou 1 : deviner() rend encore None."
    if d.shape != h.shape or not torch.allclose(d, torch.tensor([2.0, 5.0])):
        return f"Trou 1 : avec w = 3 et b = -1, les horloges 1 et 2 doivent donner 2 et 5. Tu obtiens {d.tolist()}."
    e = erreur(torch.tensor([1.0, 5.0]), torch.tensor([2.0, 2.0]))
    if e is None:
        return "Trou 2 : erreur() rend encore None."
    if e.dim() != 0 or abs(e.item() - 5.0) > 1e-6:
        return f"Trou 2 : les écarts sont -1 et 3, donc les carrés 1 et 9, et la moyenne 5. Tu obtiens {e.tolist()}."
    return None


def dessiner(w, b):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axe = plt.subplots(figsize=(8, 5), layout="constrained")
    for partie, couleur, forme, nom in (("train", "#06348b", "o", "puces pour apprendre"), ("test", "#a20013", "D", "puces cachées (examen)")):
        h, m = lire(partie)
        axe.plot(h.tolist(), m.tolist(), forme, color=couleur, markersize=6, label=nom)
    h = torch.linspace(0.8, 5, 50)
    axe.plot(h.tolist(), deviner(h, w, b).tolist(), color="#212121", linewidth=2, label="ta droite")
    axe.axhline(0, color="#767676", linewidth=1)
    axe.set_xlabel("horloge demandée (ns)", fontsize=13)
    axe.set_ylabel("marge à la fin (ns)", fontsize=13)
    axe.tick_params(labelsize=12)
    axe.spines[["top", "right"]].set_visible(False)
    axe.legend(fontsize=12, frameon=False)
    fig.savefig(ICI / "lecon1.png", dpi=130)


def main():
    probleme = verifier()
    if probleme:
        print(probleme)
        return 1
    print("Trous 1 et 2 : bons.\nApprentissage :")
    horloge, vraie = lire("train")
    try:
        w, b = apprendre(horloge, vraie)
    except TypeError as souci:
        if "NoneType" not in str(souci):
            raise
        print("Trou 3 : w.grad est vide (None). Il faut appeler e.backward() avant de corriger w et b.")
        return 1
    if w == 0:
        print("Trou 3 : w n'a pas bougé. Il manque e.backward() ou la correction de w.")
        return 1
    if b == 0:
        print("Trou 3 : b n'a pas bougé. Il faut le corriger aussi.")
        return 1
    if not torch.isfinite(w):
        print("Trou 3 : les nombres ont explosé (nan). Le pas est trop grand, ou le signe est faux : on enlève pas x gradient.")
        return 1
    if erreur(deviner(horloge, w, b), vraie) > erreur(torch.full_like(vraie, vraie.mean().item()), vraie):
        print("Trou 3 : la droite s'éloigne au lieu de se rapprocher. Regarde le signe : on enlève pas x gradient.")
        return 1
    print("\nErreur moyenne en ns (plus petit = mieux) :")
    for partie, nom in (("train", "puces pour apprendre"), ("test", "puces cachées")):
        h, m = lire(partie)
        droite, bete = (deviner(h, w, b) - m).abs().mean(), (vraie.mean() - m).abs().mean()
        verdict = ((deviner(h, w, b) >= 0) == (m >= 0)).sum().item()
        print(f"  {nom:21} ta droite {droite:.3f}   toujours la moyenne {bete:.3f}   bon verdict {verdict} sur {len(m)}, "
              f"toujours « valide » {(m >= 0).sum().item()} sur {len(m)}")
    dessiner(w, b)
    print("\nLe dessin est dans predictor/lecon1.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
