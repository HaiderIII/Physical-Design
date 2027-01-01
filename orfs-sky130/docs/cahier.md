# Cahier de notes

Ce cahier sert à apprendre : ce qui a été fait, pourquoi, ce qui a raté et ce
qu'il faut en retenir.

## Règles
- On n'efface jamais. Une erreur est ~~rayée~~, puis corrigée juste après, avec
  la date et la raison : ~~ancien texte~~ → **Corrigé le AAAA-MM-JJ :** nouveau
  texte, parce que…
- Les nouvelles entrées vont à la fin. Une entrée par étape utile, dans le même
  commit que le travail.
- On distingue ce qui a été **vérifié** (commande et résultat) de ce qui est
  **supposé**.
- Tout terme nouveau est expliqué en une phrase, dans le glossaire.
- Seule exception à la première règle : une clé, un mot de passe ou une donnée
  privée se retire tout de suite, et la clé se révoque.
- « Avec mes mots » est réservé à l'humain du projet. Une IA ne le remplit pas.

## Modèle d'entrée

```text
### AAAA-MM-JJ - Titre (auteur)
**But :**
**Fait :** commandes importantes et résultat
**Problème et cause :**
**Leçon :**
**Vérifié / supposé :**
**Question pour réviser :**
**Avec mes mots :**
```

## Glossaire
- **RTL vers GDS :** le passage du code Verilog au dessin final de la puce.
- **ORFS :** OpenROAD-flow-scripts, les scripts qui enchaînent toutes ces étapes.
- **PDK :** les fichiers qui décrivent une technologie de fabrication, ici sky130.
- **Slack :** la marge de temps d'un chemin. Négative, le signal arrive trop tard
  (setup) ou change trop tôt (hold).
- **WNS / TNS :** le pire slack négatif / la somme des slacks négatifs.
- **DRC :** la vérification des règles de dessin imposées par le fabricant.
- **PPA :** puissance, performance, surface.
- **Digest :** l'empreinte exacte d'une image Docker. Un tag peut changer, pas elle.
- **Image / conteneur :** l'image est un modèle figé qui contient les outils ; le
  conteneur est une exécution de cette image.
- **Démon Docker (`dockerd`) :** le programme, lancé en root, qui crée vraiment les
  conteneurs. La commande `docker` lui envoie seulement des demandes.
- **Socket :** un point de contact entre deux programmes, ici un fichier par lequel
  `docker` parle au démon.
- **Swap :** l'espace qui prend le relais quand la RAM est pleine, bien plus lent.
- **zram :** un swap compressé, gardé dans la RAM au lieu du disque.
- **Netlist :** la liste des cellules du circuit et de leurs connexions.
- **CTS :** la construction de l'arbre d'horloge, qui amène l'horloge aux registres.
- **Fixture :** un fichier d'exemple figé, utilisé par les tests à la place d'un run.
- **fmax :** ~~la fréquence maximale que le circuit tient d'après l'analyse de timing.~~ → **Corrigé le 2026-12-29 :** la fréquence
  maximale entre registres. Les chemins vers les broches n'y sont pas comptés, donc un slack
  négatif peut exister avec une bonne fmax.
- **Chemin critique :** le chemin dont le slack est le plus mauvais. C'est lui qui
  limite la fréquence.
- **Période minimale :** la plus courte période d'horloge que le circuit tient. C'est
  l'inverse de fmax.
- **Utilisation :** la part du cœur occupée par les cellules.
- **Temps de hold :** la durée pendant laquelle l'ancienne valeur doit rester à l'entrée
  du registre. Il peut être négatif : la limite tombe alors avant le top.
- **Contraste :** l'écart de clarté entre un texte et son fond, de 1 à 21. À partir de 7,
  le texte se lit bien, même avec une vue faible.
- **Skew :** l'écart entre les arrivées de l'horloge à deux registres.
- **Puissance interne / de commutation / de fuite :** dans les cellules quand elles
  basculent / pour charger les fils et les entrées / même quand rien ne bouge.
- **Déterministe :** qui donne toujours le même résultat avec les mêmes entrées.
- **DEF / SPEF :** le placement et le routage en texte / les résistances et capacités
  des fils.
- **LEF / vue abstraite :** la version simplifiée d'une cellule : contour, broches et
  zones interdites au routage. Pas de transistors.
- **SDC :** le fichier des contraintes de timing, dont la période d'horloge.
- **Variante :** un jeu de réglages d'un même design, rangé dans son propre dossier.
- **Banc d'essai :** le programme qui lance les essais, lit les mesures et donne le verdict.
- **Violation d'antenne :** pendant la fabrication, un long fil accumule des charges et peut abîmer un
  transistor. Une petite diode les évacue.
- **LLM :** un grand modèle de langage, un programme qui lit et écrit du texte, comme Claude.
- **Médiane / moyenne :** la valeur du milieu / la somme divisée par le nombre. Une seule très grosse
  erreur change beaucoup la moyenne, presque pas la médiane.
- **Verdict :** raté (pas de conclusion possible), non valide (une règle n'est pas tenue) ou
  valide.
- **Empreinte (hash) :** un code calculé sur un fichier. Si un seul caractère change, le code
  change aussi.
- **Journal en ajout seul :** un fichier où l'on ajoute des lignes sans jamais en modifier.
- **Cache partagé :** un résultat gardé pour ne pas le recalculer, utilisé par plusieurs runs.
- **Test par mutation :** mettre exprès une erreur dans le code pour voir si les tests la
  trouvent.
- **Recherche au hasard :** essayer des réglages tirés au sort, sans réfléchir. C'est la barre
  à battre : une méthode plus intelligente doit faire mieux avec le même nombre d'essais.
- **Graine (seed) :** le nombre qui fixe le tirage au sort. Même graine, mêmes tirages : on peut
  refaire l'expérience.
- **Budget :** le nombre d'essais autorisés, fixé avant de commencer.
- **Passage de routage :** le routeur pose tous les fils, compte ses erreurs, puis recommence là
  où il y en a, jusqu'à zéro.
- **Chute de tension (IR drop) :** la tension perdue dans les fils d'alimentation.
- **TPE :** l'algorithme de recherche d'AutoTuner. Il compare les réglages des bons et des mauvais
  essais, puis propose des réglages qui ressemblent aux bons.
- **Dichotomie :** chercher une limite en coupant l'intervalle en deux à chaque essai.
- **Réparation du timing (`repair_timing`) :** l'étape où l'outil accélère les chemins trop lents. Il
  grossit des cellules, ajoute des buffers ou échange des broches.
- **Sous-étape :** une partie d'une étape du flow, avec son propre journal. Notre script en suit 21 pour gcd.
- **Signature (clé privée / clé publique) :** la clé privée signe un message, la clé publique
  vérifie seulement qui l'a signé. On peut donc montrer la clé publique à tout le monde.
- **Maximiseur de trombones :** une histoire connue sur l'IA. Une machine dont le seul but est de
  fabriquer des trombones finit par tout transformer en trombones. Le danger vient du but.
- **Adresse noreply :** une adresse fournie par GitHub, qui relie les commits au
  compte sans montrer l'adresse personnelle.
- **Macro :** un bloc déjà dessiné, posé dans une puce comme une grosse pièce fermée. L'outil n'en voit que le
  contour et les pins (LEF) et le modèle de temps (LIB). Une mémoire en est une, mais un bloc fait par nous aussi.
- **Top / hiérarchique :** le top est le niveau le plus haut, qui assemble tout. Une puce est hiérarchique quand ses
  blocs sont finis à part, puis posés dans le top. Sinon elle est « à plat ».
- **Durcir un bloc (harden) :** le mener jusqu'au dessin final, pour pouvoir le poser ailleurs comme une macro.
- **LIB d'un bloc :** un résumé de son timing : quand ses entrées doivent arriver, quand ses sorties sont prêtes.
- **NoC (network-on-chip) :** un petit réseau dans la puce. Des routeurs font passer les messages d'un bloc à l'autre.
- **Flit :** un morceau de message, ici 64 bits. C'est ce qui avance d'un routeur à l'autre en une fois.
- **Crédit :** une place libre chez le voisin. Un routeur n'envoie que s'il lui reste un crédit, donc rien ne se perd.
- **Calque de repère (pin) :** dans le GDS de sky130, le type 16 dit seulement « ici, il y a un pin ». Le métal
  fabriqué est sur le type 20. Un pin dessiné seulement sur le type 16 n'existe pas dans la vraie puce.
- **Substrat (VNB) :** le silicium sous toutes les portes. Des cellules de prise (tap) le relient à la masse (VSS).
- **FastRoute, CUGR :** deux algorithmes d'OpenROAD pour le plan de route (global routing).
- **Contre-essai :** donner au contrôle une puce que l'on sait fausse, pour voir s'il la refuse.
- **Bruit (hasard) :** ce dont un résultat bouge quand on change un détail sans importance. Un effet plus petit que le bruit ne
  prouve rien.
- **Référence simple (baseline) :** un concurrent facile à battre en apparence. Si une IA ne le bat pas, elle n'apporte rien ici.
- **Exercice / examen (train / test) :** on règle une méthode sur des cas connus, puis on la juge sur des cas jamais vus.
- **Fausse alerte :** dire qu'il y a une panne sur une puce saine.
- **Horloge demandée / tenue :** la première est écrite dans les contraintes. La seconde est la plus rapide que la puce finie supporte.
- **Note (score, récompense) :** le nombre qui dit si un résultat est bon. Une note mal choisie peut cacher les meilleurs résultats.
- **PyTorch :** une bibliothèque Python pour les modèles qui apprennent. Elle calcule les gradients toute seule.
- **Tenseur :** une liste ou un tableau de nombres, sur lequel on calcule d'un seul coup.
- **Erreur (loss) :** un seul nombre qui dit à quel point le modèle se trompe. Apprendre, c'est le faire baisser.
- **Gradient :** pour chaque nombre à apprendre, il dit dans quel sens l'erreur monte, et à quelle vitesse.
- **Pas (learning rate) :** la taille de la correction à chaque tour. Trop petit, c'est lent. Trop grand, les nombres explosent.

## Journal

### 2026-12-24 - Premier essai sur le Mac (Claude)
**But :** préparer ORFS avec Docker.
**Fait :** image choisie, téléchargée et vérifiée. Aucun design lancé.
**Problème et cause :** seulement 25 Gio libres. La session graphique s'est aussi
fermée peu après l'ouverture de Docker Desktop, sans que la cause soit prouvée.
**Leçon :** vérifier l'espace disque et l'architecture avant de choisir la machine.
L'image est x86, donc émulée sur un Mac M4.
**Question pour réviser :** pourquoi figer l'image par son digest et non par son tag ?
**Avec mes mots :**

### 2026-12-29 - Passage sur l'IdeaPad et choix du plan (Claude)
**But :** changer de machine et comparer les avis de Mistral, Claude et ChatGPT.
**Fait :** script adapté à Linux (relu, jamais exécuté), plan écrit dans `plan.md`.
**Corrections :**
- ~~Attendre que `gcd` tourne avant de coder quoi que ce soit.~~ → **Corrigé le
  2026-12-29 :** l'infrastructure se code en parallèle, parce qu'elle ne dépend
  pas des résultats. Seule la lecture des métriques attend un vrai fichier.
- ~~Reprendre le code de `eda-copilot-openroad`.~~ → **Corrigé le 2026-12-29 :** il
  sert de référence, parce qu'il génère du Tcl et n'a pas de tests, alors que ce
  projet pilote ORFS avec `make`.
- ~~Lire les métriques dans `metrics.json`.~~ → **Corrigé le 2026-12-29 :** ORFS
  écrit `metadata.json`, d'après sa documentation.
- ~~Le mot « reward » est à éviter.~~ → **Corrigé le 2026-12-29 :** on dit « score »
  tant que rien n'est entraîné. Le même score pourra servir de reward plus tard.

**Leçon :** plusieurs avis se complètent, mais seul un run apporte une preuve.
**Question pour réviser :** pourquoi l'agent ne doit-il pas pouvoir changer l'horloge ?
**Avec mes mots :**

### 2026-12-29 - État des lieux et installation sur l'IdeaPad (Claude)
**But :** savoir ce que la machine a déjà, puis n'ajouter que ce qui manque.
**Fait :**
- Machine : IdeaPad 5 14ARE05, Ryzen 7 4800U, Ubuntu 26.04.1, amd64, 112 Gio
  libres, 14 Gio de RAM visibles, 11 Gio de swap (fichier et zram).
- Outils déjà présents : git 2.53.0, gh 2.46.0, curl 8.18.0, Python 3.14.4 et
  Docker 29.1.3. Aucun paquet installé, aucune commande sudo.
- `docker run --rm hello-world`, sans sudo : code de sortie 0.
- gh et ce dépôt passés de SSH à HTTPS, puis `gh auth setup-git`. Adresse noreply
  réglée pour ce dépôt seulement (`git config --local`).

**Choix :** garder le paquet `docker.io` d'Ubuntu au lieu de `docker-ce`, le paquet
du dépôt officiel de Docker. C'est le même moteur, et rien n'est à désinstaller.
**Problèmes et fausses pistes :**
- ~~Rien n'est installé sur la machine.~~ → **Corrigé le 2026-12-29 :** presque tout
  y était, parce que Docker avait été installé en octobre et que le dépôt était
  déjà cloné, sur une autre branche et en retard.
- Le service Docker était arrêté, ce qui ressemblait à une panne. Cause : il démarre
  à la demande. Son socket écoute, et la première commande `docker` le réveille.
- ~~`docker pull hello-world` ne change rien, l'image est déjà là.~~ → **Corrigé le
  2026-12-29 :** le tag pointait vers une version plus récente. Elle a été
  téléchargée et l'ancienne image a perdu son nom.

**Leçon :** vérifier avant d'installer. Et un tag bouge vraiment : on vient de le voir,
c'est pour cela que le script fixe l'image du flow par son digest.
**À retenir :** être dans le groupe `docker` équivaut à être root. Le démon est root et
obéit à ce groupe : `docker run -v /:/host` donne accès à tout le disque.
**Vérifié / supposé :** les versions, hello-world et l'envoi vers GitHub sont vérifiés.
Que la RAM suffise pour `gcd` est supposé : seuls 4,8 Gio étaient disponibles avec
les applications ouvertes, alors que le conteneur peut en prendre 12.
**Question pour réviser :** pourquoi `docker` marche-t-il sans sudo, alors que créer un
conteneur demande des droits root ?
**Avec mes mots :**

### 2026-12-29 - Premier run complet de gcd (Claude)
**But :** passer du RTL au GDS, puis contrôler le résultat au lieu de croire le script.
**Fait :**
- Image téléchargée, digest identique à celui du script.
- `scripts/run_orfs.sh gcd` : code 0 au premier essai, 55 s de flow et 5 s de DRC.
- `6_final.gds` : 814 404 octets, ouvert avec KLayout, cellule `gcd` de 80 x 80 µm.
- DRC du routeur : 0. DRC KLayout : 0.
- `metadata.json` créé avec `make metadata-generate` et copié dans `tests/fixtures/`.
  Aucun chemin personnel trouvé, donc rien à retirer.

**Problème et cause :** le setup n'est pas tenu. Slack -1,24 ns pour une horloge de
1,1 ns. Il vaut déjà -1,11 ns au floorplan, avant le placement : le chemin contient
trop de logique pour cette horloge, le routage n'est pas la cause principale.
**Fausses pistes :**
- La commande `klayout` n'existe pas dans l'image. On pouvait craindre un DRC
  impossible, mais ORFS utilise ici un script Python et le module KLayout.
- ~~`metadata.json` contient tout ce qu'il faut pour le verdict.~~ → **Corrigé le
  2026-12-29 :** il contient le DRC du routeur, pas celui de KLayout, qui se lit dans
  `6_drc_count.rpt`.

**Leçon :** code 0 veut dire que les outils ont fini, pas que le circuit est bon. Ici le
DRC est propre et le timing ne l'est pas.
**Vérifié / supposé :** GDS, DRC et slack sont vérifiés. Que ce slack soit normal pour
ce design est inconnu : l'image ne contient pas de valeurs de référence. Le LVS n'a
pas été lancé.
**Question pour réviser :** si le slack est déjà très négatif avant le placement,
pourquoi un meilleur routage ne suffira-t-il pas ?
**Avec mes mots :**

### 2026-12-29 - Bilan de gcd (Claude)
**But :** comprendre ce que chaque chiffre du premier run veut dire.
**Fait :** mesures et commandes notées dans `state.md`, versions dans `setup.md`. Images
de la puce regardées. La conversation avec l'IA a été perdue en route : le travail a
repris grâce aux commits, à ce cahier et à l'historique local.
**Lecture des chiffres :**
- Chemin critique : du registre `b_reg[0]` au registre `a_reg[15]`. Les données
  arrivent à 2,39 ns alors qu'il les fallait à 1,14 ns, d'où -1,24 ns de slack.
- La période minimale est 2,34 ns, soit 426 MHz au lieu des 909 MHz demandés.
- 61 violations de setup et un TNS de -51,4 ns : le problème touche beaucoup de
  chemins, pas un seul.
- Hold tenu avec +0,43 ns. Le pire chemin part de l'entrée `reset`, pas d'un registre.
- Puissance 4,59 mW : 69 % interne, 31 % commutation, fuite négligeable.

**Problème et cause :** on demande 38 % d'utilisation et on finit à 72 %. La cible de
38 % s'applique à la surface après synthèse. Ensuite, l'outil ajoute des buffers et
agrandit des cellules pour tenter de tenir l'horloge : 2313 µm² deviennent 4254 µm²,
dans un cœur qui ne grandit pas.
**Fausses pistes :**
- ~~Le routeur a fini son premier passage avec 117 violations.~~ → **Corrigé le
  2026-12-29 :** 122. Le log affiche 117 pendant le passage, puis un total de 122, dont 5
  classées « Recheck ». Les passages suivants donnent 38, 30 et 0.
- ~~La période d'horloge ne change jamais le hold.~~ → **Corrigé le 2026-12-29 :** c'est
  vrai entre deux registres, qui sont comparés sur le même front. Mais ici, le délai
  d'entrée vaut 20 % de la période (fichier SDC) : le hold depuis `reset` en dépend.

**Leçon :** une horloge irréaliste ne coûte pas que du slack. Elle fait aussi grossir la
surface, donc la puissance, sans atteindre la fréquence demandée.
**Vérifié / supposé :** les chiffres viennent des rapports. La puissance est une
estimation avec une activité par défaut. Qu'une horloge plus lente réduise la surface
est supposé : aucun autre run n'a été fait.
**Question pour réviser :** entre deux registres, pourquoi augmenter la période aide-t-il
le setup, mais pas le hold ?
**Avec mes mots :**

### 2026-12-29 - Deuxième run identique et images de la puce (Claude)
**But :** savoir si le flow donne deux fois la même puce avec les mêmes réglages.
**Fait :**
- `gcd` relancé dans `runs/repeat2`, sans toucher au premier résultat. Code 0, DRC 0.
- Netlist, placement et routage identiques à l'octet près. Mêmes slack et surface.
- Images PNG tirées du GDS avec le module Python de KLayout, dans `runs/images/`.

**Problème et cause :** les fichiers GDS et SPEF sont pourtant différents. Ils
contiennent la date de création. La géométrie, elle, est la même.
**Fausse piste :**
- ~~Il suffit de relancer le script pour refaire le run.~~ → **Corrigé le 2026-12-29 :**
  dans le même dossier, `make` verrait que tout est à jour et ne referait rien. Il faut
  un dossier neuf.

**Leçon :** si un essai donne un autre slack, on peut l'attribuer au réglage changé et
non au hasard. Et deux fichiers différents ne veulent pas dire deux puces différentes.
**Vérifié / supposé :** vérifié pour deux runs de `gcd`, sur cette machine. Supposé pour
un autre ordinateur ou un design plus gros.
**Question pour réviser :** pourquoi comparer deux GDS par leur empreinte est-il un
mauvais test ?
**Avec mes mots :**

### 2026-12-29 - Se balader dans la puce (Claude)
**But :** ouvrir la puce dans un logiciel au lieu de regarder des images fixes.
**Fait :** script `scripts/view_gui.sh`, qui ouvre l'interface d'OpenROAD contenue dans
l'image Docker. Rien n'est installé sur la machine, et `runs/` est en lecture seule.
**Leçon :** un conteneur peut afficher une fenêtre si on lui donne accès au serveur
graphique. OpenROAD montre les cellules, les fils et le timing. Un lecteur de GDS comme
KLayout montre surtout les formes finales, jusqu'aux transistors.
**Vérifié / supposé :** l'ouverture de `gcd final` est vérifiée, avec le timing chargé.
Les autres étapes n'ont pas été ouvertes.
**Question pour réviser :** pourquoi monter `runs/` en lecture seule pour regarder ?
**Avec mes mots :**

### 2026-12-29 - KLayout pour voir les transistors (Claude)
**But :** descendre jusqu'aux transistors, qu'OpenROAD ne dessine pas.
**Fait :** KLayout 0.30.14 installé par Flatpak, pour l'utilisateur seulement, sans sudo.
Le GDS de `gcd` est ouvert en lecture seule avec les couleurs sky130 de l'image.
**Changement de règle :** ~~ne pas installer KLayout sur le système.~~ → **Corrigé le
2026-12-29 :** le propriétaire l'a accepté, pour regarder seulement. Le flow et le DRC
restent dans l'image Docker, pour que les résultats ne dépendent pas de la machine.
**Leçon :** OpenROAD travaille avec une vue simplifiée des cellules (contour et broches).
Les transistors sont ajoutés à la fin, quand le GDS des cellules est fusionné.
**Vérifié / supposé :** KLayout tourne sans message d'erreur. L'IA n'a pas vu la fenêtre.
**Question pour réviser :** pourquoi le routeur n'a-t-il pas besoin des transistors ?
**Avec mes mots :**

### 2026-12-29 - gcd avec une horloge réaliste (Claude)
**But :** vérifier qu'une horloge plus lente corrige le setup et réduit la surface.
**Fait :**
- `run_orfs.sh` accepte une période : `scripts/run_orfs.sh gcd 2.5`. Il copie le SDC et
  ne change que cette ligne. Le résultat va dans la variante `clk2p5`.
- Setup : de -1,24 à +0,03 ns, plus aucune violation. DRC toujours à 0.
- Surface des cellules : de 4254 à 3597 µm², soit -15 %. La synthèse donne la même
  surface dans les deux cas, donc tout l'écart vient des étapes suivantes.
- Puissance : de 4,59 à 1,82 mW. L'horloge 2,3 fois plus lente explique presque tout,
  le reste vient des cellules en moins.

**Correction :**
- ~~Qu'une horloge plus lente réduise la surface est supposé.~~ → **Corrigé le
  2026-12-29 :** c'est vérifié pour `gcd`, entre 1,1 et 2,5 ns.

**Fausse piste :**
- ~~Une horloge plus lente donne un circuit capable d'aller aussi vite.~~ → **Corrigé le
  2026-12-29 :** la fréquence maximale baisse, de 426 à 405 MHz. L'outil arrête ses
  efforts dès que la contrainte est tenue.

**Leçon :** la contrainte guide l'outil. Trop dure, il gaspille de la surface et de la
puissance sans réussir. Raisonnable, il s'arrête quand c'est bon.
**Vérifié / supposé :** un seul run à 2,5 ns. La marge de 0,03 ns est très faible : un
autre réglage pourrait la rendre négative.
**Question pour réviser :** pourquoi le hold passe-t-il de +0,43 à +0,56 ns alors que la
période n'intervient pas entre deux registres ? Indice : regarder d'où part le chemin.
**Avec mes mots :**

### 2026-12-29 - La vue « portes » et la vue web (Claude)
**But :** retrouver une vue de backend classique : cellules, broches et fils.
**Fait :** options `--gates` et `--web` dans `view_gui.sh`, essayées toutes les deux.
**Fausses pistes :**
- ~~Ctrl+C suffit pour arrêter la vue web.~~ → **Corrigé le 2026-12-29 :** OpenROAD
  l'ignorait et le conteneur continuait en silence. Le script l'arrête lui-même.
- Un premier test cherchait les mots « Viewer url », que le script affichait déjà : il
  n'attendait donc pas le serveur. Un test peut être faux, comme le code.

**Leçon :** la même puce a deux descriptions. Le LEF suffit pour placer et router, le GDS
sert à fabriquer.
**Question pour réviser :** que manque-t-il dans un LEF pour fabriquer une puce ?
**Avec mes mots :**

### 2026-12-29 - Le cahier en PDF illustré (Claude)
**But :** avoir une version à lire et à imprimer, avec des schémas et des images.
**Fait :** `docs/cahier-pdf/cahier.pdf`, 20 pages, écrit en LaTeX. Les schémas de timing
utilisent les temps des rapports, et l'inverseur les vraies coordonnées du PDK.
**Problème et cause :** LuaLaTeX ne trouvait pas ses polices, car le paquet
`texlive-luatex` n'est pas installé. pdfLaTeX suffit, donc rien n'a été ajouté.
**Leçon :** ce fichier reste la référence. Le PDF est une photo à une date donnée : il
faut le refaire quand le cahier change.
**Question pour réviser :** pourquoi garder une seule référence quand un texte existe en
deux versions ?
**Avec mes mots :**

### 2026-12-29 - Une page pour suivre le flow (Claude)
**But :** voir où en est un run, étape par étape, et comparer deux runs sans ouvrir les logs.
**Fait :** `scripts/flow_page.py` lit les fichiers d'ORFS et écrit `runs/suivi.html`. Avec
`--watch`, la page suit un run en direct.
**Problème et cause :**
- ~~Un run arrêté s'affiche correctement.~~ → **Corrigé le 2026-12-29 :** j'ai tué un run
  pendant le placement, et la page montrait les sept étapes comme terminées. Pour un run
  arrêté, le code ne vérifiait jamais que les fichiers existaient. Les runs réussis ne
  pouvaient pas montrer cette erreur.
- La page tient aussi compte des dates : un fichier plus vieux que celui de l'étape d'avant
  vient d'un ancien run, donc il ne compte pas.

**Leçon :** tester l'échec, pas seulement la réussite. Un outil de suivi sert surtout quand
quelque chose casse.
**Vérifié / supposé :** vérifié avec `gcd` seulement. Un design plus gros reste à essayer.
**Question pour réviser :** pourquoi la présence d'un fichier ne suffit-elle pas à prouver
qu'une étape du run actuel est finie ?
**Avec mes mots :**

### 2026-12-29 - Le PDF change de style (Claude)
**But :** donner au PDF le style graphique des CFF, sans décoration inutile.
**Fait :** couleurs de base prises sur le site public des CFF : rouge, noir, gris, blanc, et
un bleu pour les données. Police TeX Gyre Heros, un clone libre d'Helvetica. Les étapes du
flow sont dessinées comme une ligne avec ses arrêts et la durée de chacun.
**Limite :** la police et le logo des CFF sont protégés, donc ils ne sont pas utilisés. Ce
cahier est personnel et n'a aucun lien avec les CFF.
**Correction :**
- ~~Rouge pour les titres, vert pour ce qui est bon.~~ → **Corrigé le 2026-12-29 :** le rouge
  servait à la fois de décoration et d'alerte. Hors couverture, il signale un problème. Une
  exception : la grille des transistors, rouge par convention dans les outils de layout.

**Leçon :** une couleur n'informe que si elle est rare et garde toujours le même sens.
**Question pour réviser :** sur la figure des étapes, laquelle faudrait-il accélérer en
premier pour raccourcir le flow, et pourquoi ?
**Avec mes mots :**

### 2026-12-29 - Des schémas tirés des données, et un contrôle automatique (Claude)
**But :** rendre les schémas plus lisibles et vérifier que les chiffres du PDF sont justes.
**Fait :** `scripts/cahier_mesures.py` lit les rapports et le PDK, et les schémas utilisent
ces valeurs. `scripts/check_cahier.py` relit tout avec un autre code. Il refait les calculs,
compare chaque nombre du PDF à sa source, et mesure les contrastes et la taille du texte.
**Erreurs trouvées dans le PDF :**
- ~~La donnée doit rester stable juste après le top.~~ → **Corrigé le 2026-12-29 :** le temps
  de hold de ce registre vaut -0,03 ns. La limite est donc à 0,26 ns, avant le top à 0,29 ns.
- ~~Slack au placement : -1,20 et -0,05 ns.~~ → **Corrigé le 2026-12-29 :** c'était la valeur
  du placement global. À la fin de l'étape, c'est -1,24 et -0,09 ns.
- ~~Le rouge vif et le gris clair conviennent au texte.~~ → **Corrigé le 2026-12-29 :** la
  lisibilité passe avant la charte. Le texte rouge est plus foncé, et le contraste du texte
  courant est d'au moins 7.

**Fausses pistes :**
- Ma première version du contrôle disait « tout est juste », mais elle ne lisait ni l'arbre
  d'horloge, ni le graphique du routeur. L'auto-test et la liste des nombres oubliés l'ont
  montré.
- Un essai d'erreur volontaire ne modifiait rien : le texte cherché n'existait pas. Le
  contrôle avait donc raison de ne rien dire.

**Leçon :** un contrôle qui dit toujours oui ne prouve rien. Il faut lui donner des erreurs
et vérifier qu'il les voit.
**Vérifié / supposé :** les nombres, les calculs et les formes sont vérifiés. Les phrases
sans chiffre sont seulement relues. Le contrôle ne dit pas non plus si les rapports
d'OpenROAD sont justes : il vérifie que le PDF les cite bien et qu'ils sont cohérents.
**Question pour réviser :** pourquoi le script de contrôle ne réutilise-t-il pas le code qui
produit les données des schémas ?
**Avec mes mots :**

### 2026-12-29 - Un site pour suivre le projet, et le piège de fmax (Claude)
**But :** suivre les papiers et le flow depuis un téléphone, et partager une page.
**Fait :** le site https://puces-ia.faiz-mohammad-perso.workers.dev montre les papiers, la
veille de la semaine et les mesures de chaque étape. Il lit les runs avec `flow_page.py`.
**Problème et cause :** au placement, à 2,5 ns, le pire slack est de -0,09 ns, mais fmax vaut
401 MHz, au-dessus des 400 MHz visés. Les deux chiffres semblaient se contredire. Le rapport
`3_detailed_place.rpt` l'explique : le chemin en retard va d'un registre à la broche
`resp_msg[15]`. Le pire chemin entre deux registres a +0,01 ns, et fmax ne regarde que ceux-là.
**Fausse piste :** mon test supposait que fmax et slack disent toujours la même chose.
**Leçon :** fmax seule ne suffit pas. C'est le pire slack qui décide.
**Vérifié / supposé :** les slacks, fmax et le chemin sont lus dans le rapport.
**Question pour réviser :** pourquoi un chemin vers une broche de sortie peut-il être en retard
alors que tous les chemins entre registres sont à l'heure ?
**Avec mes mots :**

### 2026-12-29 - Le banc d'essai : réglages, mesures et verdict (Claude)
**But :** avoir un juge automatique avant de faire jouer un LLM.
**Fait :** dans `agent/`, trois réglages permis, avec les limites publiées par ORFS pour gcd :
`CORE_UTILIZATION` de 20 à 50, `PLACE_DENSITY_LB_ADDON` de 0 à 0,2, `CTS_CLUSTER_SIZE` de 10 à
200. L'horloge n'est pas un réglage : sinon il suffirait de la ralentir pour « réussir ». Le
programme relit aussi l'horloge que l'outil a vraiment utilisée.
**Problème et cause :** quand une mesure manque, ORFS écrit « N/A ». Et quand aucun chemin n'est
contrôlé, OpenSTA donne un slack énorme, d'environ 1e30. Lu trop vite, ce serait un excellent
résultat. Ces valeurs deviennent « inconnu », et l'essai est raté.
**Leçon :** une mesure absente n'est ni zéro, ni bonne.
**Vérifié / supposé :** les deux vrais runs donnent le verdict attendu : valide à 2,5 ns, non
valide à 1,1 ns. La valeur 1e30 est testée avec un faux fichier, je ne l'ai pas vue dans un run.
**Question pour réviser :** pourquoi l'horloge ne doit-elle pas faire partie des réglages ?
**Avec mes mots :**

### 2026-12-29 - Le banc d'essai : lancer, arrêter, noter (Claude)
**But :** lancer un essai sans surveillance, et tout garder, même les échecs.
**Fait :** `python -m agent run` lance un essai à la fois, avec 10 minutes au maximum. Chaque
essai a son dossier et ne voit pas ceux des autres. Le journal `runs/trials.jsonl` contient dans
chaque ligne l'empreinte de la ligne d'avant : une ligne changée ou enlevée se voit.
18 tests utilisent un faux flow : panne, délai dépassé, mesure manquante, erreurs DRC.
**Problème et cause :** les premiers tests ne finissaient pas. Le faux flow utilisait le Python
du système, où Pydantic n'est pas installé : il s'arrêtait tout de suite, et le test attendait
un signal qui ne venait jamais. Le faux flow n'utilise plus que Python seul, et chaque attente
a une limite.
**Leçon :** un test peut aussi se bloquer. Il lui faut une durée maximale.
**Vérifié / supposé :** j'ai mis 7 erreurs exprès dans le code, une par une : les tests les
trouvent toutes. Limite connue : si on enlève les toutes dernières lignes du journal, le fichier
seul ne permet pas de le voir.
**Question pour réviser :** Docker est arrêté et l'essai échoue. Pourquoi ne faut-il pas compter
cet échec contre celui qui a choisi les réglages ?
**Avec mes mots :**

### 2026-12-29 - Le premier vrai essai du banc (Claude)
**But :** retrouver avec le banc d'essai un résultat déjà connu.
**Fait :** `python -m agent run` avec les réglages publiés et l'horloge de 2,5 ns.
**Problème et cause :** le premier essai, t0001, a raté en 5 secondes. J'avais limité chaque
essai à ses propres dossiers, mais ORFS écrit aussi une copie de la bibliothèque de timing dans
un cache partagé entre tous les runs. Ouvrir ce dossier aurait suffi, mais un essai aurait alors
pu changer le timing de tous les autres. Chaque essai a maintenant sa propre copie en mémoire.
**Résultat :** t0002 est valide, avec 5886 µm² et +0,034 ns, en 55 secondes. t0003, avec un
remplissage de 45 %, est valide aussi, avec 4848 µm² et +0,022 ns.
**Leçon :** réussir avec les réglages publiés ne suffit pas. Un banc d'essai qui oublierait les
réglages donnerait le même résultat. Il fallait un deuxième essai avec d'autres valeurs.
**Vérifié / supposé :** le DEF et la netlist de t0002 sont identiques à ceux de `clk2p5`, octet
par octet. Les trois réglages sont visibles dans les rapports d'OpenROAD pour t0003. Un délai de
10 s et un Ctrl+C ont été testés sur le vrai flow : aucun conteneur ne reste. t0003 est un seul
essai choisi à la main, il ne prouve pas que ces réglages sont les meilleurs.
**Question pour réviser :** t0003 est plus petit que t0002, et valide aussi. Qu'a-t-il perdu en
échange, et est-ce grave ?
**Avec mes mots :**

### 2026-12-29 - Vingt essais au hasard sur gcd (Claude)
**But :** savoir ce que donne le hasard seul, avant de faire concourir un LLM.
**Fait :** règles fixées avant le premier essai : 20 essais, graine 1, horloge de 2,5 ns, but =
le plus petit cœur parmi les essais valides. Commande : `python -m agent random --trials 20
--seed 1`. Durée : 18 minutes.
**Résultat :** 15 essais valides, 5 non valides, tous les 5 à cause du setup. Aucune erreur DRC.
Le meilleur est t0021 : 4444 µm², avec un remplissage de 49 %. Les réglages publiés donnent
5886 µm², et mon choix à la main (t0003) 4848 µm².
**Problème et cause :** ce but est trop facile. La surface du cœur dépend seulement du
remplissage demandé, et le maximum permis est 50 %, soit 4414 µm². Le hasard est déjà à 0,7 % de
ce maximum. Un LLM ne pourrait donc presque rien gagner, et on ne pourrait rien conclure.
**Leçon :** il faut regarder ce que donne le hasard avant de tester un LLM. Sinon, un LLM à
4444 µm² aurait semblé très fort.
**Surprise :** un remplissage de 48 ou 49 % passe, mais 42, 44 et 45 % ont raté une fois chacun.
À 42 %, t0025 passe et t0011 rate. Près de la limite, les marges sont de quelques picosecondes :
un petit changement de placement suffit à faire basculer le résultat.
**Vérifié / supposé :** les 20 essais sont dans `runs/trials.jsonl`. Une seule graine a été
essayée : une autre pourrait donner un autre meilleur essai. Aucun essai n'a été refait.
**Question pour réviser :** les deux essais à 50 % ont raté. Est-ce que cela prouve que 50 % est
impossible ?
**Avec mes mots :**

### 2026-12-29 - Des images pour chaque puce (Claude)
**But :** voir sur le site, pour chaque puce, le dessin entier, le chemin le plus lent, les
erreurs DRC, l'horloge, le placement, l'encombrement et la tension.
**Fait :** ORFS fait déjà presque toutes ces images à la fin du flow. Il manquait les erreurs DRC :
une puce finie n'en a plus aucune. Le script `scripts/drc_passes.sh` refait donc le routage sur une
copie, avec un rapport à chaque passage. Le site pose ensuite un cadre rouge sur chaque erreur.
**Problèmes et causes :**
- Le routeur n'écrit pas de rapport au premier passage. L'image montre donc le deuxième.
- Le rapport de timing liste plusieurs chemins, et le premier n'est pas toujours le pire. Pour
  t0013, il a 0,03 ns de marge, alors que le pire a 0,005 ns. Il faut prendre le plus petit slack.
- La mesure « clock_buffer » donne 8 pour t0013, mais l'arbre d'horloge a 5 amplificateurs. Les 3
  autres sont des charges d'équilibrage (`clkload`) : elles ne transportent pas l'horloge.
- La carte de tension d'ORFS montre la masse (VSS), pas l'alimentation (VDD).
**Leçon :** une légende est une affirmation. Il faut comparer l'image aux mesures avant de l'écrire.
**Vérifié / supposé :** pour les 23 puces, le deuxième routage donne le même nombre d'erreurs à
chaque passage, la même longueur de fils et le même nombre de vias que le vrai run. Le nombre
d'erreurs dessinées est égal à la mesure du deuxième passage.
**Question pour réviser :** pour t0021, le routeur compte 113 erreurs, puis 41, puis 62, puis 0.
Pourquoi le nombre peut-il remonter en cours de route ?
**Avec mes mots :**

### 2026-12-29 - Vingt essais au hasard pour la puce la plus rapide (Claude)
**But :** refaire la mesure du hasard avec un but plus utile : la fréquence la plus haute qui
passe toutes les règles.
**Fait :** l'horloge est devenue un réglage, tiré entre 0,8 et 5,0 ns (plage publiée par ORFS).
Les règles ont été écrites et publiées avant le premier essai : 20 essais, graine 1.
**Résultat :** 13 essais valides, 7 trop lents pour leur horloge. Le meilleur est t0043 :
2,452 ns, soit 408 MHz, avec 0,002 ns de marge. Aucune erreur DRC.
**Problème et cause :** l'empreinte du fichier SDC change avec l'horloge. Enlever ce contrôle aurait
été facile, mais un essai aurait alors pu changer autre chose dans ce fichier. Le banc calcule donc
l'empreinte attendue à partir du fichier publié et de la seule horloge demandée.
**Problème et cause :** le PC est tombé plusieurs fois à 400 MHz pendant les essais. Les mesures
montrent 3 à 4 W pour le processeur, 68 °C, et une batterie branchée qui ne charge pas. ~~La cause
probable est l'alimentation, pas la chaleur.~~ Correction du 2026-12-29 : plus tard, le PC est passé
de 100 °C à 400 MHz en moins d'une minute, puis est resté à 400 MHz à 69 °C. La chaleur joue donc
aussi un rôle, ~~et le chargeur reste suspect~~. Correction du 2026-12-29 : la batterie reste à 59 %
parce que le mode « conservation » du PC est activé. « Ne charge pas » est donc normal, et n'accuse
pas le chargeur. La chaleur reste la cause probable. Cela ralentit les essais sans changer leur résultat.
**Leçon :** le hasard perd beaucoup d'essais loin de la limite. Il lui a fallu 17 essais pour
dépasser 341 MHz. Une simple dichotomie irait plus vite. Il faudra donc comparer le LLM à elle
aussi : battre le hasard ne suffit pas.
**Vérifié / supposé :** un essai de contrôle (t0026) redonne t0021 octet par octet avec le nouveau
code. La vraie limite de gcd reste inconnue : aucun essai n'a testé entre 2,342 et 2,452 ns.
Ajout du 2026-12-29 : la meilleure puce, t0043, a été refaite (t0047). Le DEF et la netlist sont
identiques octet par octet.
**Question pour réviser :** t0045 vise 427 MHz et rate de 0,065 ns. Est-ce que gcd peut quand même
dépasser 408 MHz ?
**Avec mes mots :**

### 2026-12-29 - Les sous-étapes et le direct (Claude)
**But :** voir sur le site chaque sous-étape du flow, ses commandes, et suivre un run pendant
qu'il tourne.
**Fait :** `scripts/substeps.py` lit les journaux. Pendant une sous-étape, ORFS écrit
`<nom>.tmp.log`, puis le renomme `<nom>.log` à la fin : on sait donc toujours où en est le run. Le
site reçoit cet état toutes les secondes, avec une signature.
**Problèmes et causes :**
- `flow_page.py` ne voyait plus les runs en cours : depuis le banc d'essai, un run n'ouvre que ses
  propres dossiers, et le script cherchait `runs/` en entier. Corrigé.
- Le journal du routeur donne 102 erreurs au premier passage de t0021, puis 113 deux lignes plus
  loin. Il les recompte à la fin du passage. Seul le deuxième nombre est égal aux mesures.
**Leçon :** un nombre trouvé dans un journal doit être comparé à une autre source.
**Vérifié / supposé :** les erreurs par passage sont égales aux mesures pour les 37 runs comparés.
Le direct a été vu en ligne avec t0046. Huit envois faux ou abîmés ont été refusés.
**Question pour réviser :** pourquoi peut-on mettre la clé publique dans le dépôt, mais jamais la
clé privée ?
**Avec mes mots :**

### 2026-12-29 - La dichotomie sur l'horloge, et la page Tests du site (Claude)
**But :** savoir ce que vaut une méthode très simple avant de tester un LLM, et expliquer le banc
d'essai avec des schémas.
**Fait :** `agent/bisection.py` part de la plage publiée, de 0,8 à 5,0 ns, sans utiliser les anciens
essais. Il essaie le milieu : si la puce est valide, il va plus vite, sinon il ralentit. Il s'arrête
quand il reste 1 ps. Les autres réglages sont ceux publiés par ORFS. Les règles ont été publiées
avant le premier essai.
**Résultat :** 12 essais, 6 valides, 6 trop lents, aucune erreur DRC. Le meilleur est t0057 :
2,427 ns, soit 412 MHz, trouvé au 10e essai. Le hasard avait 408 MHz au 17e essai ; la dichotomie
l'a dépassé au 6e.
**Surprise :** près de la limite, la marge saute. À 2,427 ns elle est de +0,021 ns. À 2,426 ns, elle
est de -0,040 ns. À 2,431 ns, elle n'est que de +0,00006 ns. Une horloge un peu différente change les
choix du placement et du routage, donc toute la puce.
**Leçon :** la dichotomie suppose qu'une horloge plus lente est toujours plus facile. C'est presque
vrai, mais pas à quelques ps près. Elle trouve donc une limite, pas la limite.
**Vérifié / supposé :** t0060 refait t0057 : DEF et netlist identiques octet par octet. La cause des
sauts est supposée : les choix d'OpenROAD entre deux essais voisins n'ont pas été comparés.
**Question pour réviser :** t0058 (2,425 ns) rate. Est-ce que cela prouve qu'aucune puce ne passe à
2,40 ns ?
**Avec mes mots :**

### 2026-12-29 - L'algorithme d'AutoTuner dans notre banc (Claude)
**But :** une troisième référence, plus savante que le hasard, avant de tester un LLM.
**Fait :** AutoTuner est dans l'image Docker, mais sans ses bibliothèques. `agent/tpe_search.py`
utilise donc directement son algorithme par défaut, TPE, avec la même version d'hyperopt. Les
réglages, les plages et le juge sont ceux des autres concurrents.
**Problème et cause :** par défaut, AutoTuner tire ses 20 premiers essais au hasard. Avec un budget
de 20, il n'apprendrait jamais. On a choisi 5 essais au hasard, puis 15 choisis. C'est écrit dans
les règles, publiées avant le premier essai.
**Autre différence :** AutoTuner note « horloge moins marge ». Avec cette note, une puce trop lente
peut passer devant une puce valide. Ici, une puce valide passe toujours devant.
**Résultat :** 12 valides, 8 trop lentes, aucune erreur DRC. Le meilleur est t0063 : 2,498 ns, soit
400 MHz. C'est le 3e essai, donc un essai au hasard. Les 15 essais choisis n'ont pas fait mieux.
**Leçon :** une méthode savante ne gagne pas toujours. La dichotomie cherche un seul réglage et sait
que plus lent est plus facile. TPE cherche quatre réglages et ne sait rien au départ.
**Vérifié / supposé :** t0081 refait t0063 : DEF et netlist identiques octet par octet. On ne peut
pas dire que TPE est moins bon que le hasard : un seul tirage a été fait pour chacun.
**Question pour réviser :** pourquoi un AutoTuner qui fait ses 20 essais au hasard ne serait-il pas
une référence de plus ?
**Avec mes mots :**

### 2026-12-29 - Le LLM joue sur gcd (Claude)
**But :** savoir si un LLM trouve une puce plus rapide que la dichotomie, et s'il comprend ce qu'il
fait.
**Fait :** Claude Opus 5.6 passe par l'abonnement, sans clé payante. Il n'a aucun outil. Avant chaque
essai, il lit ses propres rapports de timing, donne une cause, prédit la marge, puis choisit les
réglages. Les règles ont été publiées avant le premier essai.
**Résultat :** 20 essais, 2 valides, 18 trop lents, aucune erreur DRC. Le meilleur est t0100 : 2,44 ns,
soit 410 MHz, au 19e essai. Il fait mieux que le hasard (408) et TPE (400), mais pas mieux que la
dichotomie (412).
**Ses prédictions :** 18 verdicts justes sur 20. Ce chiffre trompe : il a dit « trop lent » 20 fois sur
20. Il n'a donc prévu aucune de ses deux puces valides. Pour la marge, son erreur médiane est de
18 ps, contre 33 ps pour la règle simple. Mais son erreur moyenne est un peu plus grande : 41 ps
contre 36 ps.
**Leçon :** un bon pourcentage ne prouve rien tant qu'on ne l'a pas comparé à une réponse bête, comme
« toujours trop lent ». Et près de la limite, la chance compte autant que le choix.
**Vérifié / supposé :** t0102 refait t0100 : DEF et netlist identiques octet par octet. Les 95 noms de
portes qu'il cite existent dans les rapports. Que ses causes soient justes n'est pas noté : ce sera
le test de diagnostic. Son premier essai, à 1,1 ns, est l'horloge publiée par ORFS, et il l'écrit :
il connaissait donc déjà ce circuit.
**Question pour réviser :** pourquoi 18 verdicts justes sur 20 ne montrent-ils pas qu'il comprend ?
**Avec mes mots :**

### 2026-12-29 - La première puce riscv32i (Claude)
**But :** voir si le flow marche sur un vrai processeur, et combien de temps il prend.
**Fait :** t0103, avec les réglages publiés par ORFS et une horloge de 6,0 ns.
**Résultat :** le flow va au bout en 7 minutes, avec 1,4 Go de mémoire et aucune erreur DRC. Mais la
puce est trop lente de 0,33 ns : elle n'est pas valide. Le cœur est 27 fois plus grand que celui de
notre meilleure puce gcd du LLM, t0100.
**Problèmes et causes :**
- Le fichier de contraintes d'ORFS a une faute : un `$` de trop dans `lappend $non_clock_inputs`. La
  liste des entrées reste vide. Le journal le confirme : 65 entrées n'ont pas de délai. Les chemins
  qui partent des entrées ne sont donc pas contrôlés. On garde le fichier tel quel, pour comparer.
- Le résumé d'ORFS donnait de faux nombres d'erreurs de routage. Après le premier routage, OpenROAD a
  trouvé 3 violations d'antenne, ajouté 3 diodes, puis routé une deuxième fois. Le résumé écrase les
  nombres du premier routage. Le site lit maintenant le journal du routeur.
**Leçon :** « 0 erreur de timing » ne vaut que pour les chemins contrôlés. Il faut toujours lire les
avertissements.
**Vérifié / supposé :** les 65 entrées sont comptées par OpenROAD. On n'a pas mesuré la lenteur des
chemins non contrôlés.
**Question pour réviser :** pourquoi une puce peut-elle avoir une marge positive et quand même être
trop lente ?
**Avec mes mots :**

### 2026-12-30 - Ralentir l'horloge peut casser une puce (Claude)
**But :** comprendre un résultat bizarre de la dichotomie sur riscv32i. À 7,508 ns, la puce est valide.
À 7,506, 7,504 et 7,500 ns, elle ne l'est pas. L'écart est minuscule, mais la marge saute de -0,030 à
+0,156 ns.
**Fait :** lecture des journaux de réparation des 16 puces riscv32i. Aucune puce nouvelle.
**Résultat :** OpenROAD répare le timing à deux moments : après l'arbre d'horloge, puis pendant le
routage global. À chaque fois, il regarde sa marge estimée.
- Marge négative (à 7,508 ns : -0,045 ns) : il change 7 cellules, et la marge monte à +0,220 ns. Le
  routage en reprend une partie. Il reste +0,156 ns : valide.
- Marge positive (à 7,504 ns : +0,025 ns) : il pense que tout va bien et ne change rien. Ensuite, les
  vrais fils sont plus lents que prévu. Il manque 0,029 ns : pas valide.
**Fausse piste :** on a d'abord cru que seule la réparation après l'horloge comptait. t0107 a montré que
non : elle n'a rien changé après l'horloge, mais 8 cellules pendant le routage global.
**Problème et cause :** la dichotomie suppose que « plus lent » veut dire « plus facile ». C'est faux ici.
Son premier essai, à 7,5 ns, a raté. Elle n'a donc jamais essayé plus vite.
**Leçon :** une petite marge estimée est un piège. Il vaut mieux demander un peu plus que le strict
nécessaire. Et une méthode de recherche dépend toujours d'une hypothèse : il faut la connaître.
**Vérifié / supposé :** les marges et le nombre de cellules changées sont lus dans les journaux. On n'a
pas essayé de demander plus de marge à l'outil. Le réglage existe (`SETUP_SLACK_MARGIN`), mais aucun
concurrent n'y a droit.
**Question pour réviser :** pourquoi une marge estimée de +0,025 ns est-elle plus dangereuse ici qu'une
marge estimée de -0,045 ns ?
**Avec mes mots :**

### 2026-12-30 - Le LLM joue sur riscv32i (Claude)
**But :** voir si le LLM fait mieux sur un vrai processeur que sur la petite puce gcd.
**Fait :** 12 essais, comme les autres. Il ne sait pas que d'autres jouent. Il reçoit les règles, ses
propres essais et des rapports de timing.
**Résultat :** 6,43 ns, soit 156 MHz (t0127). La dichotomie a 7,508 ns, soit 133 MHz. Il a trouvé sa
première puce valide au 4e essai, à 6,5 ns.
**Comment il a fait :** il a lu le rapport et trouvé le chemin qui bloque : banc de registres, chaîne de
retenue de l'ALU, sortie `aluout`. Il a vu que cette sortie perd 20 % de la période. Puis il a ralenti
l'horloge par petits pas et changé trois réglages.
**Ses prédictions :** 9 verdicts justes sur 12. Mais répondre « raté » à chaque fois donne aussi 9 sur 12.
Pour la marge, il est meilleur que la règle simple : 15 ps d'erreur médiane contre 51.
**Ce qu'on ne sait pas :** si le gain vient de ses réglages ou seulement de son horloge. Un essai à 6,43 ns
avec les réglages publiés le dira. Il est décidé avant d'être lancé.
**Leçon :** gagner contre une méthode malchanceuse n'est pas trouver la limite. Il faut toujours demander
« contre qui ? » et « pourquoi ? ».
**Vérifié / supposé :** les marges viennent d'OpenROAD, et les noms de cellules qu'il cite sont tous dans
les rapports. Il connaît peut-être déjà ce circuit public : son premier choix est l'horloge publiée.
**Question pour réviser :** pourquoi « 9 verdicts justes sur 12 » ne prouve-t-il rien ici ?
**Avec mes mots :**

### 2026-12-30 - Le bilan de riscv32i, et deux vérifications (Claude)
**But :** comparer les quatre concurrents, puis savoir si les réglages du LLM servaient à quelque chose.
**Fait :** 12 essais chacun, puis deux puces hors concours, décidées avant d'être lancées.
**Résultat :**
- LLM : 6,43 ns, 156 MHz. TPE : 6,639 ns, 151 MHz. Dichotomie : 7,508 ns, 133 MHz. Hasard : 7,873 ns, 127 MHz.
- Première vérification : la puce du LLM, refaite, est identique octet par octet (t0152).
- Deuxième vérification : à 6,43 ns avec les réglages publiés, il manque 0,167 ns (t0153). Les réglages du
  LLM étaient donc nécessaires à cette horloge.
**Problème et cause :** la commande a rendu le code 1, et le système a écrit « échec ». Ce n'était pas une
panne : notre programme rend 1 quand la puce n'est pas valide.
**Précision :** les vrais fils ne coûtent pas toujours du temps. C'était le cas des 16 premières puces. Sur 49
puces, la marge change de -0,241 à +0,078 ns entre la dernière estimation et la fin.
**Leçon :** TPE a trouvé sa meilleure puce pendant ses tirages au sort. Un bon résultat ne prouve pas une bonne
méthode. Il faut regarder comment il est arrivé.
**Vérifié / supposé :** tout vient du journal et des fichiers. Une seule partie par concurrent : on ne sait pas
si l'ordre resterait le même une autre fois.
**Question pour réviser :** pourquoi fallait-il décider la deuxième vérification avant de la lancer ?
**Avec mes mots :**

### 2026-12-30 - La première puce ibex (Claude)
**But :** voir si le flow marche sur ibex, un processeur plus grand, et combien de temps il prend.
**Fait :** t0154, avec les réglages publiés par ORFS et une horloge de 8 ns. Avant, il a fallu corriger notre
script : les sources d'ibex sont dans un dossier qui porte un autre nom (`ibex_sv`).
**Résultat :** 23 minutes, 2,2 Go de mémoire au maximum, aucune erreur DRC. La puce est trop lente de
0,232 ns : elle n'est pas valide. Il y a 643 mm de fils, contre 266 mm pour riscv32i.
**Problème et cause :** après le routage global, il ne manquait que 0,029 ns. Les vrais fils ont coûté 0,203 ns de
plus. C'est le même piège que sur riscv32i : l'estimation est trop optimiste.
**Leçon :** avant de comparer, il faut vérifier que les règles permettent au moins de refaire la puce publiée. Les
plages d'ORFS ne le permettaient pas : 9 ns au minimum, alors que son horloge est de 8 ns.
**Décidé :** 12 essais par concurrent. Il faut environ 19 heures pour les quatre, donc plus d'une nuit.
**Vérifié / supposé :** les mesures sont dans le journal. Une seule puce ibex : on ne sait pas encore si le temps
reste le même avec une autre horloge.
**Question pour réviser :** pourquoi l'estimation avant le routage détaillé peut-elle se tromper ?
**Avec mes mots :**

### 2026-12-30 - uart-blocks, la première puce hiérarchique (Claude)
**But :** voir une macro de près. Toutes nos puces étaient à plat, sans macro. Ici, on fabrique un bloc, puis on le
pose dans une autre puce.
**Fait :** le design `gf180/uart-blocks` publié par ORFS, sans rien changer : `scripts/run_blocks.sh gf180/uart-blocks`.
Le récepteur (`uart_rx`) est fabriqué seul, du code au GDS. Puis ORFS écrit son LEF et son LIB. Puis il fabrique le
top (`uart`), avec l'émetteur en cellules normales et le récepteur en macro.
**Résultat :** 2 min 46 pour les deux, 0,5 Go de mémoire.
- Le bloc : 216,5 x 216,5 um, 469 cellules sans le remplissage, 0 erreur de routage, marge setup +0,525 ns.
- Le top : 430 x 430 um, 1 macro et 574 cellules, 0 erreur de routage, marge setup +0,357 ns, hold +0,454 ns.
**À retenir :** le chemin le plus lent du top va d'un pin jusqu'à la macro. Le LIB du bloc y compte pour 1,71 ns :
c'est le temps que le signal passera encore dans le bloc avant son registre. Le top connaît donc le timing du bloc
sans voir ses cellules.
**Limite :** dans l'image, gf180 n'a ni règles DRC KLayout ni LVS. Il n'y a que le contrôle du routeur. Et ORFS y mesure
le timing dans le meilleur cas (corner `BC`), donc ces marges sont optimistes. sky130 a les deux contrôles.
**Vérifié / supposé :** les chiffres viennent des rapports du run. Le timing dans le pire cas n'a pas été mesuré.
**Question pour réviser :** que perd l'outil quand il ne voit pas l'intérieur de la macro ? Et que gagne-t-il ?
**Avec mes mots :**

### 2026-12-30 - Un réseau de quatre routeurs : le code et son test (Claude)
**But :** faire notre propre puce hiérarchique : un routeur fabriqué une fois, posé quatre fois, en carré 2x2.
**Fait :** le routeur existe déjà : `dynamic_node`, du processeur OpenPiton (Princeton, licence BSD), dans l'image ORFS.
J'ai écrit le top qui relie les quatre (`designs/src/noc2x2/noc2x2.v`) et un test (`scripts/sim_noc.sh`).
**Résultat :** 6 016 messages arrivent entiers, dans l'ordre et au bon endroit. Un message d'un seul flit prend 2 cycles dans
son propre routeur, et 5 ou 6 cycles pour aller dans le coin opposé.
**Preuve que le test sert :** deux réseaux abîmés exprès sont refusés. Dans l'un, un fil de donnée vient du mauvais
routeur. Dans l'autre, un fil de crédit est coupé, et le réseau se bloque.
**Fausses pistes :** la simulation ne se terminait pas. J'ai d'abord cru que le compilateur C++ était bloqué : c'était faux, mon
filtre cachait le programme qui travaillait. La vraie cause : Yosys recollait tout dans une seule fonction de 16 000
lignes. Avec `-noflatten`, tout le test prend 18 secondes.
**Leçon :** un test qui passe ne prouve rien tant qu'on ne l'a pas vu échouer sur une erreur connue.
**Vérifié / supposé :** c'est le code Verilog qui est simulé, pas encore la puce dessinée.
**Question pour réviser :** pourquoi un seul fil de crédit coupé peut-il bloquer tout un réseau ?
**Avec mes mots :**

### 2026-12-30 - Le réseau 2x2 devient une puce : les premiers essais (Claude)
**But :** dessiner le routeur, puis le poser quatre fois dans la grande puce.
**Fait :** un même côté du routeur touche toujours le côté opposé d'une copie de lui-même. J'ai donc demandé que les pins
se fassent face (264 paires contrôlées). Un signal part d'un routeur et arrive dans le suivant pendant le même cycle : le
cycle est partagé, 50 % pour celui qui envoie, 45 % pour celui qui reçoit, 5 % pour le fil.
**Essai raté 1, horloge à 5 ns :** il manque 1,66 ns après l'arbre d'horloge. Un demi-cycle ne suffit pas pour traverser
l'aiguillage. Horloge passée à 8 ns (125 MHz).
**Essai raté 2, à 8 ns :** il manque encore 0,33 ns. Cette fois, ce sont mes contraintes qui étaient fausses. L'horloge met
0,9 ns à traverser le routeur, et je faisais comme si le voisin la recevait tout de suite. Or le voisin est le même
routeur : il la reçoit avec le même retard.
**Essai 3 :** le timing passe. Le routeur seul est propre : 0 erreur de dessin et le LVS dit « Netlists match ». Mais il
reste 3 fils trop lents à basculer et 1 porte trop chargée : une petite porte pousse un long fil de sortie (2,04 ns, 1,49
permis). Je n'ai pas relevé la limite : j'ai demandé à l'outil de réparer avec 20 % de marge, et relancé.
**Erreur de ma part :** j'ai mis une limite de 580 secondes aux contrôles de la grande puce. Elle les a coupés avant la fin.
Un contrôle coupé n'est ni réussi ni raté : `scripts/check_blocks.sh` n'a plus de limite.
**Leçon :** une contrainte fausse donne une réponse fausse, même avec un outil parfait. Avant d'accuser la puce, relire ce
qu'on lui a demandé.
**Vérifié / supposé :** les essais ratés sont gardés dans `runs/blocks/noc2x2_5ns` et `runs/blocks/noc2x2_8ns_essai1`.
**Question pour réviser :** pourquoi le temps d'un signal entre deux routeurs doit-il être partagé entre eux ?
**Avec mes mots :**

### 2026-12-30 - Le réseau 2x2 : un trou de métal, puis une puce juste (Claude)
**But :** finir la grande puce et la contrôler vraiment : dessin (DRC) et circuit (LVS).

**1. Le trou.** OpenROAD disait : 0 erreur, tous les fils reliés. Le LVS de la grande puce a dit non : chaque routeur n'avait
que 3 connexions au lieu de 697. Sur le métal 3, le métal du routeur s'arrête à 588,34 um et le fil de la grande puce commence
à 588,80 um. Entre les deux, il n'y a que le calque de repère du pin, qui n'est pas du métal.
**Cause :** la table KLayout de sky130 dans ORFS écrit les pins seulement sur le type 16. Pour une puce seule, ça ne se voit pas.
**Correction :** la même table, avec chaque pin aussi sur le type 20 (`scripts/run_blocks.sh`). Avant : 0 pin sur 693 en métal.
Après : 693 sur 693. `scripts/check_pins.py` le vérifie en quelques secondes. La puce uart-blocks, en gf180, n'a pas ce défaut :
32 sur 32.

**2. Les signaux trop lents.** ~~Il manquait de la marge.~~ Faux, corrigé le 2026-12-30 : avec 20 % de marge, il y en a eu 6 au
lieu de 3. La vraie cause : après le routage, l'outil ajoute des diodes d'antenne et refait le plan de ces fils. Avec CUGR,
il ne trouvait plus de place et faisait de grands détours : environ 550 um pour 270 um. Plus aucune étape ne répare après.
Autre fausse piste : poser 467 diodes plus tôt. Le routeur en a quand même ajouté 65, et il restait 9 dépassements.
**Ce qui marche :** FastRoute au lieu de CUGR (0 dépassement). Une marge de 50 % marche aussi, mais elle ne fait que supporter
les détours.

**3. La masse et le substrat.** Avec les pins corrigés, le LVS disait encore non, pour une seule raison : dans le routeur, VSS et VNB
étaient vus comme deux fils. La règle du contrôle ne les relie que dans la puce du haut. J'ai vérifié dans le dessin que le
lien existe : 2 805 cellules de prise par routeur, chacune avec un contact entre le substrat et la masse. J'ai alors
appliqué la même ligne aux blocs (`scripts/check_blocks.sh`).
**Contre-essai :** avec cette règle, l'ancienne puce au trou est toujours refusée.

**Résultat, version finale (`runs/blocks/noc2x2_f`), à 8 ns (125 MHz) :**
- Routeur : 10 072 cellules, marge setup +0,079 ns, hold +0,494 ns, 0 signal trop lent, DRC 0, LVS identique.
- Réseau : 1 316 x 1 325 um, 4 macros et 12 304 cellules, setup +1,530 ns, hold +0,858 ns, DRC 0, LVS identique.

**Erreurs de ma part :** une limite de temps qui coupait les contrôles, un DRC « à plat » qui a manqué de mémoire (4 Go), et un script
modifié pendant qu'il tournait (la fin s'est mal affichée, les journaux des contrôles sont complets).
**Leçon :** « 0 erreur » veut dire « 0 erreur dans ce que l'outil regarde ». OpenROAD lit le LEF, le LVS lit le dessin final. Il
faut les deux.
**Vérifié / supposé :** un seul coin de température et de tension (typique). OpenROAD ne connaît pas la puissance des macros dans la
grande puce : sa chute de tension ne les compte pas. Le DRC d'ORFS contrôle les métaux et la grille, pas les couches des
transistors, qui viennent des cellules déjà vérifiées du PDK (supposé).
**Question pour réviser :** pourquoi le DRC disait-il 0 erreur alors qu'il manquait du métal ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : chaque panne laisse-t-elle une trace ? (Claude)
**But :** savoir si une IA comprend pourquoi une puce rate. On met une seule panne connue dans une puce, et l'IA devra la trouver
en lisant les rapports. Avant de lui poser la question, il faut vérifier que la réponse est dans les rapports.
**Fait :** 31 puces `gcd` (`diagnosis/faults.py`, `diagnosis/build.py`), dont 6 saines. `diagnosis/signs.py` les compare.
**Résultat :**
- Trace nette dans la marge à 2,5 ns : horloge trop rapide (-0,592 et -1,245 ns), tampons d'horloge trop faibles (-0,347),
  retard d'horloge de l'extérieur oublié (-0,288), réparation coupée (-0,076 et -0,138).
- L'outil s'arrête et donne la raison : 2 cas de couches, 2 de forme, 3 de remplissage. Trop facile pour une question.
- Aucune trace : antennes non réparées, et le deuxième arbre d'horloge. Les deux puces ont les mêmes mesures que la saine.
**Le hasard, mesuré :** trois puces saines presque pareilles ont de +0,016 à +0,040 ns de marge à 2,5 ns, et de +0,063 à +0,106 ns
à 3 ns. Sur `gcd`, un écart de moins de 0,05 ns ne prouve donc rien.
**Piège évité :** sans délais d'entrée, la puce rate de 0,037 ns. J'aurais pu accuser la panne. Mais c'est la taille du hasard : à
3 ns, l'effet disparaît. La vraie trace est ailleurs, un avertissement au début : « 35 input ports missing set_input_delay ».
**Leçon :** une cause ne se lit pas toujours dans la marge. Il faut donner à l'IA plusieurs rapports : contraintes, arbre d'horloge,
réparation, routage.
**Autre leçon :** à 3 ns, couper la réparation ne change rien du tout, car il n'y avait rien à réparer. Une panne sans effet n'est
pas une question.
**Vérifié / supposé :** `gcd` seulement. `riscv32i`, plus gros, est en cours.
**Question pour réviser :** pourquoi faut-il fabriquer plusieurs puces saines avant d'accuser une panne ?
**Avec mes mots :**

### 2026-12-30 - Le cahier entier en PDF (Claude)
**But :** pouvoir lire toutes les notes sur papier ou sur un téléphone. Le PDF illustré `cahier.pdf` s'arrête au 29 décembre et
ne parle que de `gcd`.
**Fait :** `scripts/cahier_notes.py` transforme ce fichier en `docs/cahier-pdf/notes.pdf`, sans changer un mot. Il ajoute un
sommaire, quelques images de puces, et des lignes vides pour écrire « Avec mes mots » à la main.
**Contrôle :** le script relit le PDF et cherche chaque ligne du cahier dedans. Il s'arrête en erreur s'il en manque une.
**Leçon :** une copie faite à la main vieillit. Une copie faite par un script se refait en une commande.
**Question pour réviser :** quel fichier faut-il corriger en cas d'erreur, `cahier.md` ou `notes.pdf` ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : l'exercice sur gcd (Claude)
**But :** faire jouer l'IA sur `gcd`, et la comparer à un petit programme qui n'a aucune intelligence.
**Fait :**
- `diagnosis/evidence.py` prépare la fiche montrée : une liste de lignes permises. Les journaux impriment parfois le réglage
  fautif (`-aspect_ratio 3`, la liste des tampons d'horloge). Ces lignes sont cachées, et un contrôle refuse une fiche qui en
  garde une.
- `diagnosis/rules.py` est le petit programme : une dizaine de seuils sur la même fiche.
- `diagnosis/quiz.py` pose la question et corrige. La cause doit être la bonne, et chaque phrase citée doit être dans la fiche.
**Résultat sur 23 puces :**
- Petit programme : 22 causes justes. IA (Opus 5.6) : 20. Hasard : 1 sur 10 en moyenne.
- Aucune fausse alerte sur les 6 puces saines, pour les deux. Toutes les citations de l'IA sont vraies.
- Les 3 erreurs de l'IA (`layers-c`, `repair-c`, `full-c`) sont des puces qui marchent quand même. Elle a répondu « rien ». C'est
  défendable : la panne est là, mais elle ne fait aucun mal.
**Problèmes et causes :**
- `tree-b` donne exactement la même fiche qu'une puce saine. Personne ne peut répondre : la question est retirée.
- Le journal perdait le texte des citations, car deux données portaient le même nom. Le premier passage de l'IA (15 justes sur 15)
  est arrêté et gardé à part, puis tout est rejoué depuis le début.
**Leçon :** sur `gcd`, l'IA ne fait pas mieux que dix seuils. Mais ces seuils ont été écrits en connaissant les réponses. C'est un
exercice déjà corrigé, pas un examen. L'examen est `riscv32i` : le petit programme est figé dans le commit `7a9568f`, avant la
lecture du premier rapport de ces puces.
**Vérifié / supposé :** une seule réponse de l'IA par puce, donc on ne sait pas si elle répondrait pareil une autre fois. Les noms des
causes sont donnés dans la question, ce qui aide beaucoup.
**Question pour réviser :** pourquoi un score de 22 sur 23 ne prouve-t-il presque rien ici ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : un examen avec un faux corrigé (Claude)
**But :** faire passer l'examen sur `riscv32i`, avec des règles figées avant de voir les puces.
**Fait :** 13 puces `rv-*`, à 8 ns. 12 sont finies. `rv-full` (cœur rempli à 70 %) est coupée après une heure : le routeur avait encore
24 000 erreurs.
**Problème et cause :** ~~les puces `rv-healthy-a` et `rv-healthy-b` sont saines.~~ Faux, corrigé le 2026-12-30 : elles ratent de 0,254 et
0,438 ns. Le chemin en cause va d'une entrée (`instr`) à une sortie (`aluout`), sans registre entre les deux. Les délais d'entrée et de
sortie prennent 20 % de la période chacun. Il reste 60 % de 8 ns, donc 4,8 ns, et la logique en demande environ 5,05.
J'avais choisi 8 ns sans fabriquer d'abord une puce saine. Le petit programme a répondu « horloge trop rapide » : il avait
raison, et mon corrigé avait tort.
**Correction :**
- Les deux puces deviennent des cas « horloge trop rapide ». C'est un changement après coup, donc il est noté ici.
- Les autres puces à 8 ns ont deux problèmes à la fois. Elles ne comptent pas. Elles serviront peut-être à une version plus dure.
- Nouvel examen à 9 ns (`rv9-*`). Trois puces saines d'abord. Les pannes ne se fabriquent que si les trois sont valides.
- `diagnosis/rules.py` et `diagnosis/evidence.py` ne changent pas. L'IA n'a encore rien lu de `riscv32i`.
**Autre découverte :** le hasard est plus grand ici. Remplir un peu moins le cœur change la marge de 0,18 ns, contre moins de 0,05 ns
sur `gcd`.
**Leçon :** avant de noter les autres, il faut vérifier le corrigé. Une puce est saine parce qu'on l'a mesurée, pas parce qu'on n'y a
rien changé.
**Vérifié / supposé :** les marges viennent des rapports finaux. Que 9 ns suffise est une estimation, à mesurer.
**Question pour réviser :** pourquoi un chemin d'une entrée à une sortie n'a-t-il que 60 % de la période ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : une réserve pour les vrais fils (Claude)
**But :** obtenir trois puces `riscv32i` vraiment saines, avant de fabriquer les pannes.
**Fait :** `rv9-healthy-a`, `-b` et `-c`, à 9 ns. ~~9 ns suffisent.~~ Faux, corrigé le 2026-12-30 : elles ratent de 0,090, 0,054 et 0,018 ns. Le
contrôle a arrêté la chaîne, donc aucune panne n'a été fabriquée pour rien.
**Problème et cause :** l'outil répare jusqu'à une marge estimée juste au-dessus de zéro : 0,004, 0,026 et 0,038 ns. Puis les vrais fils
coûtent un peu plus que l'estimation. C'est le piège déjà vu sur `riscv32i` le même jour.
**Correction :** troisième examen (`rvm-*`), à 9 ns, avec `SETUP_SLACK_MARGIN=0.2`. L'outil continue donc de réparer jusqu'à 0,2 ns de
réserve. Le réglage est le même pour toutes les puces, saines ou non : il n'aide pas à deviner la panne.
**Outil :** `diagnosis/sound.py` dit si une puce est saine. Essai sur des cas connus : il accepte les six puces saines de `gcd` et refuse
`rv9-healthy-c`.
**Leçon :** ralentir l'horloge ne donne pas de réserve, car l'outil s'arrête dès que ça passe. Il faut lui demander la réserve.
**Vérifié / supposé :** les marges sont mesurées. Que 0,2 ns suffise est supposé, les puces sont en cours.
**Question pour réviser :** pourquoi une horloge plus lente ne donne-t-elle pas forcément plus de marge à la fin ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : deux puces saines sur trois ne suffisent pas (Claude)
**But :** vérifier que 0,2 ns de réserve suffit à 9 ns.
**Fait :** `rvm-healthy-a`, `-b` et `-c`. Marges finales : +0,038, +0,040 et -0,042 ns. ~~0,2 ns suffit.~~ Faux, corrigé le 2026-12-30.
**Problème et cause :** l'outil n'atteint pas la réserve demandée. Après la dernière réparation, il a 0,159, 0,139 et 0,118 ns. Puis les vrais
fils coûtent 0,10 à 0,16 ns. À 9 ns, la logique est donc encore trop serrée.
**Choix :** ne pas retirer la troisième puce pour « réussir ». On passe à 10 ns, avec 0,3 ns de réserve (`rvx-*`).
**Leçon :** la réserve doit être plus grande que l'erreur de l'estimation, et l'horloge doit laisser la place de l'atteindre.
**Vérifié / supposé :** les trois puces sont mesurées. À 10 ns, le risque est que certaines pannes ne fassent plus de mal. Elles seront alors
comptées à part.
**Question pour réviser :** pourquoi serait-ce une erreur de garder seulement les deux puces qui passent ?
**Avec mes mots :**

### 2026-12-30 - Test de diagnostic : l'examen sur riscv32i (Claude)
**But :** savoir si l'IA trouve pourquoi une puce a un problème, mieux qu'un petit programme à seuils.
**Fait :** 18 puces `riscv32i` : 5 saines, 3 à l'horloge trop rapide, 10 avec une autre panne (à 10 ns, 0,3 ns de réserve). Les trois puces
saines `rvx-*` ont été contrôlées avant de fabriquer les pannes : +0,247, +0,054 et +0,255 ns. Le petit programme n'a pas changé
depuis le commit `7a9568f`. L'IA répond trois fois par puce, nombre fixé avant de jouer.
**Résultat :**
- Petit programme : 16 sur 18. IA : 16 sur 18 à la majorité des trois réponses, et 49 réponses justes sur 54. Hasard : 1 sur 10.
- Aucune fausse alerte sur les puces saines, pour les deux. Les 193 citations de l'IA sont toutes dans les rapports.
- Ils se trompent à des endroits différents. L'IA trouve `rvx-tree-b`, que le petit programme rate : elle a vu 200 registres sur un
  seul tampon d'horloge, contre une dizaine dans une puce saine, et 0,36 ns d'écart entre les arrivées.
- L'IA rate `rvx-layers` deux fois sur trois : la couche met5 manque, et un signal est trop lent. Le petit programme la trouve.
- Les deux ratent `rvx-full`, un cœur rempli à 68 % à la fin. La puce est valide, donc la question est discutable.
**Leçon :** l'IA ne bat pas une dizaine de seuils quand les pannes sont connues d'avance. Son avantage possible est ailleurs : elle a trouvé
un problème pour lequel je n'avais pas écrit de seuil.
**Attention à la confiance :** sur `rvx-full`, elle se trompe en se disant sûre à 95 %. Une IA sûre d'elle n'a pas toujours raison.
**Vérifié / supposé :** chaque panne n'a qu'une ou deux puces, c'est peu. Trois réponses sur 18 (horloge trop rapide) étaient déjà connues
par le premier examen raté. La liste des causes est donnée dans la question, ce qui aide les deux.
**Suite possible, plus dure :** deux pannes à la fois (9 puces `rv-*` sont déjà prêtes), ou une question sans liste de causes.
**Question pour réviser :** deux concurrents ont 16 sur 18. Pourquoi faut-il quand même regarder lesquelles ils ratent ?
**Avec mes mots :**

### 2026-12-30 - PyTorch, leçon 1 : préparer une droite qui apprend (Claude)
**But :** apprendre PyTorch sur nos propres puces. Faiz écrit le code du modèle, Claude explique et corrige.
**Fait :**
- `predictor/data.py` lit les essais `gcd` déjà faits et écrit `predictor/gcd.csv` : 94 puces aux réglages tous différents. 75 servent à
  apprendre, 19 sont cachées pour l'examen. Le partage dépend des réglages seulement : il ne change pas si on relance.
- `predictor/lecon1.py` a trois trous à remplir et vérifie chacun. `predictor/lecon1.md` explique la leçon.
- PyTorch est installé dans `.venv-torch`, à part. Le concours `ibex` utilise `.venv`, on n'y touche pas.
**Essais du contrôle :** les erreurs classiques donnent chacune un message clair (trou vide, gradient oublié, mauvais signe, `b` oublié).
Deux messages étaient mauvais et sont corrigés : gradient oublié (erreur Python obscure) et pas trop grand (le signe était accusé).
**Repère :** avec des réponses justes, gardées hors du dépôt, la droite se trompe de 0,098 ns en moyenne sur les puces cachées.
Répondre toujours la moyenne se trompe de 0,225 ns. Le verdict valide ou non est bon pour 13 puces cachées sur 19.
**Leçon :** toujours comparer un modèle à une réponse bête. Dire « valide » à chaque fois donne déjà 11 sur 19.
**Vérifié / supposé :** les nombres sont mesurés sur ce PC. 19 puces cachées, c'est peu : une ou deux de plus ne prouvent rien.
**Question pour réviser :** pourquoi cache-t-on 19 puces au modèle ?
**Avec mes mots :**

### 2026-12-31 - ibex : le classement final (Claude)
**But :** finir le concours sur le plus gros circuit, avec 12 essais pour chacun des quatre concurrents.
**Résultat :**
- L'IA gagne : 10,2 ns, soit 98 MHz (t0163, son 8e essai). La dichotomie suit avec 91 MHz. TPE et le hasard ont 85 MHz tous les deux.
- Aucune erreur DRC, et le hold est bon partout. Toutes les puces ratées sont trop lentes pour l'horloge demandée.
**Vérifications :**
- t0204 refait la puce gagnante : le dessin et la liste des portes sont identiques, octet par octet.
- t0205 prend les réglages publiés par ORFS à la même horloge : la puce rate de 0,700 ns. Les réglages de l'IA servaient donc.
**Prédictions de l'IA :** 7 verdicts justes sur 12. Répondre toujours « trop lente » en aurait 9. Pour la marge, elle se trompe de 152 ps
(médiane), contre 233 ps pour la règle simple.
**Leçon :** l'IA cherche bien, mais elle ne prévoit pas mieux qu'une réponse toujours pareille.
**Vérifié / supposé :** une seule partie par concurrent. L'ordre pourrait changer une autre fois.
**Question pour réviser :** pourquoi faut-il essayer les réglages publiés à la même horloge que la puce gagnante ?
**Avec mes mots :**

### 2026-12-31 - La note du concours cachait les puces les plus rapides (Claude)
**But :** comprendre un point étrange. Demandée à 8 ns, la puce publiée manque de 0,232 ns. Demandée à 10 ns, elle manque de 0,377 ns. Plus on
lui laisse de temps, plus elle rate !
**Fait :** `scripts/real_limit.sh` prend une puce finie et cherche l'horloge la plus rapide qu'elle tient vraiment. Le dessin et les fils ne
changent pas, seul l'outil de timing travaille. 102 puces `ibex` et `riscv32i` mesurées.
**Contrôle :** à la fin, le script revient à l'horloge de départ et doit retrouver la même marge. Il l'a retrouvée pour les 102 puces.
**Résultat sur `ibex` :**
- Les 10 puces demandées à 8 ns ou moins tiennent toutes entre 8,10 et 8,49 ns. Celles demandées à 9,9 ns ou plus ne font pas mieux que 10,06 ns.
- La plus rapide est t0191 : demandée à 6,98 ns, elle tient 8,10 ns, soit 123 MHz. Le concours l'a classée « trop lente ».
- Les 13 puces les plus rapides sont toutes classées « trop lentes ». La gagnante, t0163, tient 10,09 ns, soit 99 MHz.
- Avec cette mesure, l'ordre serait TPE, le hasard, l'IA, puis la dichotomie.
**Résultat sur `riscv32i` :** l'IA reste au niveau du meilleur : 6,41 ns contre 6,38 ns pour TPE.
**Cause probable, pas prouvée :** quand la marge est très négative, OpenROAD agrandit beaucoup plus de portes. t0191 a 19 % de surface de
cellules en plus que t0163.
**Pourquoi l'IA ne l'a pas vu :** elle n'a jamais demandé moins de 9,9 ns. La règle ne la poussait pas à essayer : une puce trop lente
vaut zéro, même si elle est la plus rapide de toutes.
**Le classement ne change pas :** la règle était fixée avant le premier essai. On note le défaut, on ne change pas la règle après coup.
**Leçon :** une note mal choisie cache les meilleurs résultats. Si un modèle apprend avec cette note, il apprendra à éviter les bonnes puces.
**Fausses pistes de mon script :**
- Relire les fils (SPEF) une deuxième fois donnait des marges fausses. Il faut les lire une seule fois.
- Les délais d'entrée s'ajoutaient d'une horloge à l'autre. Il faut effacer l'ancienne horloge avant de lire la nouvelle.
- Avec des bornes entières (6 et 17), le calcul du milieu se faisait en entiers : le script a tourné 49 minutes pour rien.
**Question pour réviser :** une puce « ratée » peut-elle être plus rapide qu'une puce « valide » ? Comment ?
**Avec mes mots :**

### 2026-12-31 - Un cahier pour apprendre PyTorch (Claude)
**But :** donner à Faiz de quoi commencer PyTorch à partir de zéro, avant de remplir les trous de la leçon 1.
**Fait :**
- `docs/cahier-pdf/pytorch.pdf` : Python utile, tenseur, erreur, gradient, pas, puces cachées, messages d'erreur, exercices avec réponses.
- `predictor/mes-notes.md` : la feuille où Faiz écrit ses réponses, ses essais et ses erreurs.
- `scripts/check_pytorch.py` lance les 12 exemples du PDF et compare avec le résultat imprimé. Il refait aussi le tableau et les exercices.
**Choix :** les exemples ne sont pas ceux de la leçon. Donner la solution ferait gagner cinq minutes et perdre l'apprentissage.
**Contrôle du contrôle :** avec deux nombres faussés exprès dans une copie, le script signale les deux.
**Problème et cause :** dans Python interactif, une boucle doit être suivie d'une ligne vide, sinon la suite donne une erreur. C'est écrit dans le PDF.
**Leçon :** un exemple imprimé peut être faux sans que personne le voie. Il faut l'exécuter.
**Vérifié / supposé :** les résultats sont vérifiés. La clarté du texte ne l'est pas : c'est à Faiz de dire ce qui bloque.
**Question pour réviser :** pourquoi remet-on les gradients à zéro à chaque tour ?
**Avec mes mots :**

### 2027-01-01 - PyTorch, leçon 1 : la droite apprend (Claude)
**But :** comprendre comment un modèle apprend, en écrivant les lignes soi-même.
**Fait :**
- Faiz a écrit les cinq lignes de `predictor/lecon1.py` : deviner, mesurer l'erreur, demander les gradients, corriger `w` et `b`.
- Résultat : marge = 0,612 × horloge − 1,606. Sur les 19 puces cachées, l'erreur moyenne est de 0,098 ns, contre 0,225 ns pour la moyenne.
- Quatre pas essayés. 0,001 est trop lent : erreur 0,1085 après 3 000 tours. 0,02 et 0,05 arrivent à 0,0180. 0,2 explose en moins de 100 tours.
- `docs/cahier-pdf/pytorch.pdf` est réécrit pour être imprimé : 28 pages, une couleur par grandeur, les maths à côté du code.
**Erreurs utiles :**
- Aller dans le sens du gradient fait monter l'erreur. Il faut aller dans l'autre sens.
- On bouge de pas × gradient, pas du pas tout seul.
- Un fichier non enregistré donne l'ancien résultat. Un 0,02 tapé à la place de 0,2 aussi trompe : il faut relire ce qu'on a lancé.
**Ce que la droite rate :** ses 26 mauvais verdicts sont tous entre 2,2 et 2,8 ns. La marge y reste près de zéro, et une droite ne peut pas plier.
**Leçon :** la plus grosse erreur, vers 1 ns, n'est pas la plus gênante. Celle qui change le verdict est près de zéro.
**Vérifié / supposé :** tous les nombres et les 27 exemples sont refaits par `scripts/check_pytorch.py`. La cause de la marche plate est probable, pas prouvée :
OpenROAD répare le timing jusqu'à zéro, puis s'arrête.
**Question pour réviser :** pourquoi un pas plus grand n'est-il pas toujours plus rapide ?
**Avec mes mots :**
