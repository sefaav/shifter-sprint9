# Shifter · Sprint 9

Les tâches du sprint 9 de [Shifter](https://github.com/Shifter-Swent/shifter), leurs dépendances et la file de priorité de chaque personne. Reprise de la [vue du sprint 8](https://github.com/Dimspronos/shifter-sprint8).

Site : https://sefaav.github.io/shifter-sprint9/

La page lit le Scrum Board à chaque chargement, avec un token GitHub `read:project` que chacun colle une fois (il reste dans son navigateur, jamais dans ce repo). Sans token, elle lit l'API publique et le dernier `board.json`.

Nouveau par rapport au sprint 8 :

- une section **S'il reste du temps** dans la vue d'ensemble : les 40 tâches du backlog sans personne, classées par ce que M3 note, puis le retour des coachs ([#839](https://github.com/Shifter-Swent/shifter/issues/839)), puis ce que chacune débloque ;
- `board.json` est rafraîchi toutes les trois heures par [`.github/workflows/board.yml`](.github/workflows/board.yml), qui lance `sync_board.py` avec le secret `BOARD_TOKEN` : statuts, assignations, estimations, priorités et dépendances restent à jour sans que personne ait à coller un token. Le secret ne sort jamais de l'Action ; la page publiée ne reçoit que `board.json`.

## Mettre en place le rafraîchissement

1. Créer un [token fine-grained](https://github.com/settings/personal-access-tokens/new) en lecture seule sur `Shifter-Swent/shifter` : *Issues: read* et *Projects: read*.
2. L'enregistrer dans ce repo comme secret `BOARD_TOKEN` (*Settings → Secrets and variables → Actions*).
3. Lancer l'action une fois à la main (*Actions → Refresh the board snapshot → Run workflow*).
