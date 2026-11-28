# Journaux du site web

Le service Docker `web` capture la sortie standard et les erreurs de l’application avec le pilote `local`.
La rotation limite la conservation à trois fichiers de 10 Mo avant compression et supprime les plus anciens.
Les paramètres sont définis dans `compose.yaml`, sans dépendre de la configuration par défaut du démon.

Lire les derniers messages avec `docker compose logs --tail 50 web` ou suivre avec `docker compose logs -f web`.
Docker gère et compresse ses propres fichiers ; aucun `logrotate` externe ne doit les modifier.
La configuration prend effet à la recréation du conteneur lors du déploiement, pas sur un conteneur existant.
Les journaux Apache/nginx de l’hôte et le serveur Pi ne sont pas modifiés. Aucune rotation réelle de fichiers
n’est simulée par les tests : la configuration résolue est vérifiée, la rotation appartient au moteur Docker.

Code : `compose.yaml` ; image de tests : `docker/tests/Dockerfile`.
Test : `tests/test_deployment_logging.py` ; exploitation : `docs/DEPLOIEMENT.md`.
Référence : [pilote local Docker](https://docs.docker.com/engine/logging/drivers/local/).

Configuration vérifiée en production le 28/11/2026 lors de la 1.31 : pilote `local` et limites conformes au Compose testé.
