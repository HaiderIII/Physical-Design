# Leçon 1 : une droite qui apprend

**But :** deviner la marge d'une puce `gcd` à partir de son horloge, sans fabriquer la puce.
**Pour débuter en douceur :** lis d'abord le cahier d'apprentissage, `docs/cahier-pdf/pytorch.pdf`. Tes réponses vont dans `predictor/mes-notes.md`.
**Durée des calculs :** quelques secondes, sans carte graphique.

## L'idée
On a déjà fabriqué 94 puces `gcd` avec des réglages différents. Pour chacune, on connaît l'horloge demandée et la marge à la fin.
On cherche une formule qui passe près de tous ces points. La plus simple est une droite :

    marge devinée = w × horloge + b

`w` est la pente, `b` la hauteur au départ. Au début, on ne les connaît pas. **Apprendre, c'est trouver de bonnes valeurs pour `w` et `b`.**
Un grand modèle de langage fait la même chose, avec des milliards de nombres au lieu de deux.

## Les cinq mots
- **Tenseur :** une liste ou un tableau de nombres. `torch.tensor([1.0, 2.0])` contient deux horloges. `3 * t` multiplie tous les nombres d'un coup.
- **Erreur (loss) :** un seul nombre qui dit à quel point on se trompe. Zéro serait parfait.
- **Gradient :** pour chaque nombre à apprendre, il dit dans quel sens l'erreur monte, et à quelle vitesse.
- **Pas (learning rate) :** la taille de la correction à chaque tour.
- **Puces cachées (test) :** 19 puces que le modèle ne voit jamais pendant l'apprentissage. Elles servent d'examen.

## Un tour d'apprentissage
1. **Deviner** les marges avec `w` et `b`.
2. **Mesurer l'erreur** : prendre l'écart de chaque puce, le mettre au carré, faire la moyenne. Le carré empêche un écart de +1 et un
   écart de -1 de s'annuler. Il punit aussi beaucoup plus les grosses erreurs.
3. **Demander les gradients** avec `e.backward()`. PyTorch remonte tout le calcul et remplit `w.grad` et `b.grad`.
4. **Corriger** : le gradient montre où l'erreur monte, donc on va dans l'autre sens. C'est pour cela qu'on **enlève** `pas × gradient`.
5. Recommencer 3 000 fois.

Imagine que tu descends une montagne dans le brouillard. Tu ne vois pas la vallée, mais tu sens la pente sous tes pieds. Tu fais un petit
pas vers le bas, et tu recommences. Un pas trop petit : c'est très long. Un pas trop grand : tu sautes par-dessus la vallée.

## À toi
Ouvre `predictor/lecon1.py` et remplis les trois trous marqués « À TOI ». Il faut 5 lignes en tout. Puis lance, depuis le dossier `orfs-sky130` :

```bash
.venv-torch/bin/python predictor/lecon1.py
```

Le programme vérifie chaque trou et te dit ce qui ne va pas. Lance-le aussi souvent que tu veux, tu ne peux rien casser.

## Après
Ouvre `predictor/lecon1.png` et réponds avec tes mots, dans `predictor/mes-notes.md` :
1. Où la droite se trompe-t-elle le plus ?
2. Les points forment-ils vraiment une droite ? Pense à ce que fait OpenROAD quand la marge estimée devient positive.
3. Essaie `pas=0.2`, puis `pas=0.001`. Que se passe-t-il ?

## Installer (déjà fait sur ce PC)
```bash
uv venv --python 3.12 .venv-torch
uv pip install --python .venv-torch/bin/python --index-url https://download.pytorch.org/whl/cpu torch
uv pip install --python .venv-torch/bin/python numpy matplotlib
```
