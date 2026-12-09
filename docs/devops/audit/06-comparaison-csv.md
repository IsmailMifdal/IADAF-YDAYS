# 06 — Comparaison avec le CSV des problèmes connus

## 1. Recherche du CSV

| Recherche | Commande (lecture seule) | Résultat |
|---|---|---|
| Fichiers versionnés de la branche `207-audit-docker-devops` | `git ls-files \| grep -iE '\.(csv\|tsv)$'` | **Aucun** |
| Arborescence de travail, y compris les fichiers ignorés (hors `node_modules`) | `find . -iname '*.csv'` | **Aucun** |
| Historique git de toutes les branches locales et distantes | `git log --all --name-only -- '*.csv' '*.tsv' '*.xlsx'` | **Aucun** fichier CSV, TSV ou XLSX n'a jamais été commité |
| Dossier personnel de l'utilisateur (profondeur 3) et chemins contenant `IADAF` | `find ~ -maxdepth 3 -iname '*.csv'`, `find / -iname '*.csv' -path '*IADAF*'` | **Aucun** |

**Conclusion : aucun CSV de problèmes connus n'est disponible.** Cet audit ne peut donc ni identifier de doublons, ni distinguer les problèmes déjà documentés des nouveaux, ni repérer des problèmes « résolus dans le code ». Aucun contenu de CSV n'a été supposé ou reconstitué. La colonne « Statut CSV » de tous les tableaux vaut « Aucun CSV disponible ».

## 2. Sources de problèmes connus présentes dans le dépôt (à défaut de CSV)

Sans CSV, la comparaison a porté sur les limites que l'équipe documente déjà elle-même. Cela permet de séparer ce qui est déjà connu de ce qui est apporté par l'audit.

| Source | Problèmes déjà documentés par l'équipe |
|---|---|
| [`SECURITY.md` § « Limites actuelles », « Reste à faire »](../../../SECURITY.md) | Pas d'antivirus, pas de journal des accès aux pièces, frontend = frontière de confiance, rate limit en échec ouvert, verrouillage par e-mail, transfert hors UE (OpenAI), conservation comptable, `public.lead_emails` à purger |
| [`DEPLOYMENT.md` § « Limites connues », § 10](../../../DEPLOYMENT.md) | Serveur unique sans HA, suppressions perdues entre la dernière sauvegarde et un sinistre, checklist avant ouverture (AIPD, DPA, sauvegarde testée, sondes) |
| [`docs/architecture/decisions/0001-…md`](../../architecture/decisions/0001-adopt-proportional-clean-architecture.md) | Suppression prévue de `user-service`, code mort de la gateway, Eureka « sans bénéfice observable » mais conservé |
| [`docs/rgpd/aipd-preparation.md`](../../rgpd/aipd-preparation.md) | AIPD requise, non encore menée |
| Références de tickets dans l'historique git | ISM-23, ISM-38, ISM-109, ISM-115, ISM-116 (Linear) ; issues GitHub #64, #70, #139 à #164 : contenu non accessible depuis le dépôt |

### Constats de l'audit déjà connus de l'équipe (documentés)

| ID audit | Correspondance dans la documentation |
|---|---|
| SEC-05 (sauvegardes) | DEPLOYMENT § 6 et § 10 : la procédure existe, sa mise en œuvre est à prouver |
| SEC-06 (AIPD) | SECURITY.md (Pièces déposées), DEPLOYMENT § 10, aipd-preparation.md |
| SEC-10 (antivirus) | SECURITY.md « Limites » des pièces déposées |
| SEC-11 (rate limit en échec ouvert) | SECURITY.md « À connaître » |
| CMP-07 (serveur unique) | DEPLOYMENT « Limites connues » |
| ARCH-05 (user-service sans usage) | ADR-0001, étape 1 |
| SEC-01 (en partie) | SECURITY.md : « une compromission du frontend compromet tout le backend ». **Non documenté** : chaque service peut aussi signer |

### Constats nouveaux (non trouvés dans la documentation existante)

SEC-01 (étendu), SEC-02, SEC-03, SEC-04, SEC-07, SEC-08, SEC-09, SEC-12, SEC-13, SEC-14, SEC-15, SEC-16, SEC-17 ; CMP-01 à CMP-06, CMP-08 à CMP-11 ; CI-01 à CI-14 ; DOCK-01 à DOCK-12 ; ARCH-01 à ARCH-04, ARCH-06, ARCH-07.

> Ces listes reflètent le contenu du dépôt, pas l'éventuel backlog Linear ou GitHub de l'équipe, qui n'a pas pu être consulté.

## 3. Éléments à vérifier dès qu'un CSV sera fourni

1. Indiquer le chemin du fichier, ou le déposer hors du dépôt pour ne pas modifier le projet.
2. Rapprocher ses lignes des 61 identifiants de cet audit (colonnes attendues : identifiant, composant, description, gravité, statut).
3. Pour chaque ligne marquée « ouverte », vérifier dans le code si elle est déjà traitée. Plusieurs mesures récentes pourraient correspondre à d'anciens tickets : comptes PostgreSQL par service, `REVOKE CREATE`, retrait de Keycloak, CSP à nonce, compilateurs exclus de l'image IA, actions épinglées par SHA.
4. Mettre à jour la colonne « Statut CSV » des documents 02 à 05 et le décompte du README.
