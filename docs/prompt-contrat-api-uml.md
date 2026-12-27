# Prompt — génération du PDF « Contrat d'API et diagrammes UML »

Prompt utilisé pour produire `docs/contrat-api-uml.pdf` (via `docs/build_contrat_pdf.py`).
À journaliser comme tout prompt du groupe agentique (date, modèle, durée, corrections humaines).

---

```text
Contexte : projet M2 DFS&DE (Università di Corsica), groupe 4 = groupe agentique du projet A
« Répartition des services d'enseignement ». Stack : FastAPI, PostgreSQL 16, psycopg3,
React 19. Référent data (DE) : Mhand. Référent API (DFS) : Touil. Tout est au statut PROPOSÉ.

Sources à lire (ne rien inventer en dehors d'elles) :
- docs/openapi-projet-A.yaml : contrat d'API du projet A (H-005)
- db/projet_a.sql : tables du projet A (H-002, H-004)
- db/init.sql : tables du socle commun
- CHANGELOG.md : propositions H-001 à H-005 et questions ouvertes

Tâche : écrire un script Python docs/build_contrat_pdf.py qui génère un PDF A4 en français,
docs/contrat-api-uml.pdf, sans rien installer :
- les tableaux d'API sont lus dans le YAML (le PDF ne doit jamais diverger du contrat) ;
- les diagrammes sont écrits en Mermaid et rendus par Edge ou Chrome en headless
  (--print-to-pdf), avec mermaid@10.9.1 chargé depuis cdn.jsdelivr.net.

Contenu du PDF, dans cet ordre :
1. Page de garde : titre, projet A, groupe 4, référents, version et nombre d'opérations,
   date, statut « PROPOSÉ — à valider avec le groupe 1 », fichiers sources.
2. Sommaire et conventions : JWT Bearer, rôles ADMIN/MANAGER/TEACHER/STUDENT, « (soi) »,
   HETD (CM x1,5 ; TD x1 ; TP x1), cycle DRAFT -> VALIDATED, volume dépassé = 409 bloquant,
   sur-service = alerte non bloquante, audit_logs, aucun appel LLM dans l'application.
3. Diagrammes UML, chacun avec un titre et une phrase d'explication :
   a. cas d'utilisation (Admin, Gestionnaire, Enseignant, système Projet B) ;
   b. classes / modèle de données (erDiagram) : tables du projet A et tables du socle reliées ;
   c. états d'une affectation (DRAFT, VALIDATED, transitions = routes) ;
   d. états d'un vœu (PENDING, ACCEPTED, REJECTED) ;
   e. séquence authentification (login, appel, refresh, logout) ;
   f. séquence affectation manuelle (403, verrou SELECT FOR UPDATE, 409 VOLUME_EXCEEDED,
      409 YEAR_VALIDATED, 201 + TEACHER_OVER_SERVICE) ;
   g. séquence génération automatique (dry_run, assignment_runs, MANUAL conservées) ;
   h. séquence validation (409 UNCOVERED_HOURS) puis lecture par le projet B ;
   i. déploiement : Docker Compose (front, API, base), projet B, et à part l'outillage
      de développement (Claude Code et ses sous-agents -> modèle Claude en ligne), hors application.
4. Contrat d'authentification du socle (H-003) : 11 routes, rôles, réponses.
5. Contrat du projet A : un tableau par tag (méthode colorée, route, résumé, description,
   rôles x-required-roles, paramètres avec * si obligatoire, corps, codes de réponse).
6. Schémas de l'API : un tableau par schéma (champ, type, description), allOf déplié.
7. Codes d'erreur HTTP, codes métier stables, questions ouvertes du CHANGELOG.

Contraintes Mermaid : pas de point-virgule ni d'accolades dans les libellés de séquence,
pas d'emoji, libellés avec caractères spéciaux entre guillemets.
Mise en page : A4, marges 16 x 14 mm, chaque chapitre sur une nouvelle page,
pas de coupure au milieu d'un diagramme ou d'une ligne de tableau.

Vérifications à faire avant de rendre :
- le script s'exécute sans erreur et produit le PDF ;
- les 9 diagrammes sont rendus (aucun « Syntax error » dans le DOM) ;
- chaque opération du YAML apparaît dans le PDF.
```
