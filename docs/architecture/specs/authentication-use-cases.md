# Cas d'utilisation et règles — authentication

Les règles métier de l'authentification et ses cas non triviaux (ISM-107, GitHub #142).

- **Décisions d'architecture** : ADR-0002. Les autres cas tiennent en une ligne dans
  `../diagrams/authentication/01a-use-case-account.md` et `01b-use-case-billing-and-consent.md`.
- **Statut « prévu »** : réalisé par `user-service` ; le front fait aujourd'hui l'essentiel.
- **« Étape n »** : étape du plan de migration de l'ADR-0002 ; **« pas n »** : pas du scénario
  d'un cas.
- **`T<n>`** : traitement du registre (`docs/rgpd/registre-des-traitements.md`) ; sa mise à jour,
  et celle des sous-traitants : ADR-0002 § Protection des données dès la conception.

## Règles communes

### Jetons et sessions

| Règle | Valeur |
|---|---|
| Jeton d'accès | JWT, 15 minutes, `sub` = UUID du compte |
| Jeton de rafraîchissement | 256 bits aléatoires, stocké en SHA-256, 7 jours, usage unique |
| Famille | les jetons issus d'une même connexion ; un jeton réutilisé révoque toute sa famille ; le front ne lance qu'un rafraîchissement par session, dans son proxy, et partage la paire (ADR-0002, question 2) |
| Révocation de toutes les sessions | changement ou réinitialisation du mot de passe, « se déconnecter partout », effacement ; tous les comptes au rejeu après une restauration (UC9, ADR-0002, question 5) |
| Déconnexion de cet appareil | sa famille seulement |
| Après une révocation | le jeton d'accès vit encore 15 minutes au plus |
| Session en base | empreinte, famille, compte, dates ; ni IP ni navigateur |
| Jeton anonyme | 15 minutes, sans `sub`, `scope=anonymous` ; routes de l'assistant listées dans l'ADR-0002 |

### Comptes et mots de passe

| Règle | Valeur |
|---|---|
| Mot de passe (inscription, réinitialisation, changement) | 12 caractères à 72 octets UTF-8 ; bcrypt coût 12, celui du front aujourd'hui |
| Mot de passe existant de plus de 72 octets | vérifié tel quel (bcrypt compare les 72 premiers octets) ; la connexion, le mot de passe actuel (UC5) et la preuve (UC7) acceptent jusqu'à 200 caractères ; jamais réencodé (ADR-0002, question 1) |
| Mots de passe compromis | refusés s'ils figurent dans une liste |
| Mot de passe existant plus court | valable jusqu'à son prochain changement |
| Pas d'énumération | connexion et réinitialisation : même réponse, même temps, compte ou non |
| Hash factice | même coût que les vrais ; l'e-mail part hors de la requête |
| Inscription | révèle encore un compte existant ; seule sa limitation de débit la freine (§ Limitation de débit) |
| Adresse vérifiée | un compte à mot de passe l'est à la confirmation du lien (UC1) ou à la réinitialisation (UC4, pas 4) ; un compte Google, quand Google la déclare vérifiée (UC3, 3a) ; un compte copié du front à l'étape 5, à la date de la copie (ISM-164) |
| Compte non vérifié | ne se connecte pas (UC2, 2c) ; une réinitialisation (UC4) le vérifie, car son lien prouve l'accès à la boîte ; effacé 7 jours après sa création (§ Conservation) |
| Pas de liaison | un compte a un mot de passe ou un identifiant Google, jamais les deux |
| E-mail d'alerte | après changement ou réinitialisation du mot de passe ; dit quoi faire si ce n'est pas le titulaire |
| Échec d'envoi | journalisé ; le changement tient |
| E-mails | langue envoyée par le client (fr, en, ar, es ; fr par défaut) ; URL des liens prise dans la configuration, jamais dans l'en-tête `Host` |

### Prospection (UC14, UC15)

| Règle | Valeur |
|---|---|
| Inscription aux e-mails d'information | même réponse, adresse nouvelle ou connue ; version du texte consenti gardée ; un nouveau consentement relance la durée de conservation |
| Désinscription | par une action de la personne, jamais à la simple ouverture du lien (messageries et antivirus ouvrent les liens) |
| Lien bien formé mais inconnu | même réponse qu'un lien valide |
| Portée | retrait du consentement (RGPD, art. 7.3) et opposition à la prospection (art. 21.2) ; page publique, sans session |

### Limitation de débit (`user-service`)

Valeurs reprises du front, sauf la preuve d'effacement (nouvelle). Compteurs en empreintes HMAC
(T5) ; une adresse compte même sans compte (pas d'énumération). Autres services : ADR-0002
(Limitation de débit).

| Route | Clé | Limite |
|---|---|---|
| Connexion (UC2) | IP ; adresse | 20 par 15 minutes ; 10 par 15 minutes |
| Inscription (UC1) | IP | 5 par heure |
| Nouveau lien de confirmation (UC2, 2c) | IP ; adresse | 5 par heure ; 3 par heure |
| Lien de confirmation (UC1, pas 4) | IP | 10 par 15 minutes |
| Demande de réinitialisation (UC4) | IP ; adresse | 5 par heure ; 3 par heure |
| Lien de réinitialisation (UC4, pas 4) | IP | 10 par 15 minutes |
| Changement de mot de passe (UC5) | compte | 10 par 15 minutes |
| Preuve d'effacement (UC7) | compte | 10 par 15 minutes ; un compteur pour les deux preuves, distinct de celui d'UC5 |
| Inscription aux e-mails d'information (UC14) | IP | 5 par heure |
| Désinscription (UC15) | à fixer | à fixer à l'étape 3 bis |
| Connexion Google (UC3), rafraîchissement | IP | à fixer à l'étape 3 |
| Nonce Google (UC3) | IP | à fixer à l'étape 3 |
| Jeton anonyme (UC8) | IP ; appels sans `X-Forwarded-For` (le front) : un compteur à part, sur `POST /api/auth/anonymous` seulement | IP : à fixer à l'étape 3 ; front : 60 par heure (ADR-0002, question 11) |
| Notification Stripe | — | aucune (ADR-0002) |

### Conservation

Une purge tourne chaque jour : une donnée sert jusqu'à la durée indiquée, puis la purge suivante
l'efface ; une session révoquée, un lien utilisé ou annulé, un nonce utilisé sont effacés
aussitôt.

| Donnée | Durée |
|---|---|
| Lien de confirmation de l'adresse (empreinte) | 24 heures, ou jusqu'à son usage |
| Compte non vérifié (nom, adresse, empreinte du mot de passe) | 7 jours après sa création ; un nouveau lien ne prolonge pas ce délai |
| Lien de réinitialisation (empreinte) | 30 minutes, ou jusqu'à son usage |
| Jeton de rafraîchissement (empreinte, famille, compte, dates) | 7 jours après son émission, ou jusqu'à la révocation de sa famille |
| Nonce d'effacement (UC7) | 5 minutes, ou jusqu'à son usage |
| Nonce Google (UC3) | 5 minutes, ou jusqu'à son usage |
| Compteurs de débit (empreintes HMAC), dans chaque service | 48 heures (plus que la plus longue fenêtre, 24 heures) |
| Tâche du second passage (identifiant du compte) | jusqu'à sa réussite ; si l'échec dure, jusqu'à l'effacement à la main (UC7, 7a) |
| Journal des effacements (identifiant, date) | 30 jours (plus que les 14 jours des sauvegardes), puis purgé |
| Adresse de prospection | 3 ans après le dernier consentement |
| Registre des ventes (sans identité directe) | 10 ans (Code de commerce, L123-22), puis purgé ; hors de l'effacement d'un compte |

### Questions ouvertes

- Source de la liste des mots de passe compromis, fixée à l'étape 3 ; un service externe irait
  dans `docs/rgpd/sous-traitants.md`.
- Nombre de nonces d'effacement (UC7) : un nouveau remplace-t-il le précédent ? Cela bornerait
  les nonces sans limite de débit propre ; fixé avec le code de l'étape 3.
- Les onze questions de l'ADR-0002 sont tranchées (2026-12-06) : ADR-0002 § Questions ouvertes.
- Inscription sans énumération : réponse toujours « consultez votre courrier », et un e-mail
  « vous avez déjà un compte » à une adresse connue ; hors ISM-164, à décider par Ismail.
- Stockage du jeton de désinscription (UC15) : en clair dans le front aujourd'hui ; empreinte
  dans `user-service` ? Fixé à l'étape 3 bis.

## UC1 — Créer un compte avec un mot de passe (prévu)

| | |
|---|---|
| Acteurs | Visiteur ; service d'e-mail |
| Intérêts | Visiteur : un compte à son adresse ; IADAF : seulement de vraies adresses, et personne ne prend l'adresse d'un autre |
| Garantie minimale | aucun compte vérifié ; aucune session |
| Succès | compte à l'adresse vérifiée ; le visiteur peut se connecter (UC2) |

1. Le visiteur saisit son nom, son adresse e-mail et un mot de passe.
2. Le système crée le compte, non vérifié, envoie un lien de confirmation (durée :
   § Conservation) et indique de consulter son courrier.
3. Le visiteur ouvre le lien et confirme (bouton).
4. Le système consomme le lien et marque l'adresse vérifiée, sans ouvrir de session ; jamais à
   la simple ouverture du lien (messageries et antivirus ouvrent les liens).

| Ext. | Si | Alors |
|---|---|---|
| 2a | trop d'inscriptions (IP) | refus, indique quand réessayer ; échec |
| 2b | mot de passe hors règles | refus ; retour à 1 |
| 2c | adresse déjà prise, compte vérifié ou non | refus (révèle le compte : § Comptes et mots de passe), renvoi vers la réinitialisation (UC4) ; échec |
| 2d | l'envoi échoue | échec journalisé ; le compte attend ; un nouveau lien se demande à la connexion (UC2, 2c) |
| 4a | lien inconnu, expiré ou déjà utilisé (compte effacé après 7 jours compris) | refus, renvoi vers la connexion (UC2), la réinitialisation (UC4) ou une nouvelle inscription ; échec |
| 4b | trop de tentatives (IP) | refus, indique quand réessayer ; échec |

- **Lien** : 256 bits aléatoires, stocké en SHA-256, usage unique ; un nouveau lien annule les
  précédents, comme pour la réinitialisation (UC4).
- **Pourquoi** (ISM-164) :
  - 24 heures : le courrier arrive parfois tard, et beaucoup lisent le lien le lendemain ; le
    risque reste faible, car le lien ne fait que confirmer l'adresse.
  - Pas de session au pas 4 : un lien volé ne donne aucun accès ; il faut encore le mot de passe.
  - Effacement à 7 jours, sans prolongation : une inscription abandonnée ne garde pas de
    données (minimisation).
  - Une nouvelle inscription ne remplace pas un compte non vérifié : le titulaire, en cliquant,
    confirmerait le mot de passe choisi par un tiers.
  - Adresse prise par un tiers : le titulaire réinitialise le mot de passe (UC4) ; le lien
    vérifie l'adresse, remplace le mot de passe du tiers et révoque ses sessions.
- **E-mail de confirmation** : sans le nom (choisi par qui s'inscrit, pour une adresse que
  personne n'a encore confirmée) ; dit quoi faire si ce n'est pas le titulaire.
- **Données** : nom, adresse, empreinte du mot de passe et date de vérification (T1) ; lien
  (T1) ; adresse transmise au service d'e-mail (T1) ; compteurs (T5).

## UC2 — Se connecter avec un mot de passe (prévu)

| | |
|---|---|
| Acteur | Visiteur |
| Intérêts | Visiteur : retrouver son espace ; IADAF : un tiers ne devine ni un mot de passe ni l'existence d'un compte |
| Garantie minimale | aucune session ; la réponse ne dit pas si l'adresse a un compte |
| Succès | session ouverte, renouvelée sans mot de passe tant que le visiteur revient dans les 7 jours |

1. Le visiteur saisit son adresse e-mail et son mot de passe.
2. Le système normalise l'adresse et vérifie le mot de passe.
3. Le système ouvre une session.

| Ext. | Si | Alors |
|---|---|---|
| 2a | trop de tentatives (IP ou adresse) | refus sans vérifier, indique quand réessayer ; échec |
| 2b | adresse sans compte, compte Google seul ou mot de passe faux | même message, même temps ; échec |
| 2c | compte non vérifié, mot de passe juste | refus, adresse à confirmer ; le visiteur peut demander un nouveau lien, sur la même requête (mot de passe juste exigé), qui annule les précédents sans prolonger l'effacement (limite : § Limitation de débit) ; échec |

- **Données** : adresse et empreinte du mot de passe lues (T1) ; session (T1) ; adresse transmise
  au service d'e-mail pour un nouveau lien (2c, T1) ; compteurs (T5).
- **Rafraîchissements simultanés** : le front n'en lance qu'un par session et partage la paire
  (ADR-0002, question 2).

## UC3 — Se connecter avec Google (prévu)

| | |
|---|---|
| Acteurs | Visiteur ; Google (fournisseur d'identité) |
| Intérêts | Visiteur : entrer sans mot de passe ; IADAF : aucune connexion Google n'ouvre le compte d'un autre |
| Garantie minimale | aucune session ; aucun compte créé ni modifié |
| Succès | comme UC2 ; le compte, sans mot de passe, est rattaché à l'identifiant Google |

1. Le visiteur choisit Google ; le client demande un `nonce` à `user-service`, puis Google
   authentifie le visiteur et renvoie identifiant, adresse (vérifiée ou non), nom et photo.
2. Le système vérifie le jeton d'identité (JWKS de Google, `iss`, `aud` parmi les clients
   d'IADAF, `exp`, `nonce`).
3. Le système applique les cas ci-dessous, dans l'ordre.
4. Le système remplace la photo par celle de Google (aucune si Google n'en renvoie pas), ne
   touche ni au nom ni à l'adresse, et ouvre une session.

| Cas, dans l'ordre | Alors |
|---|---|
| 3a. Google ne déclare pas l'adresse vérifiée | refus ; échec |
| Compte rattaché à cet identifiant | connexion |
| 3b. Compte sans mot de passe ni identifiant, même adresse (créé avec Google avant la bascule) | rattaché une seule fois ; connexion |
| 3c. Compte à mot de passe, même adresse | refus, renvoi vers UC2 ou UC4 ; échec |
| 3d. Compte rattaché à un autre identifiant, même adresse | refus sans dire qu'un compte existe, contact des mentions légales proposé ; échec |
| Sinon | création du compte, adresse vérifiée (3a), avec le nom et la photo de Google |

| Ext. | Si | Alors |
|---|---|---|
| 1a | trop de tentatives (IP) | refus, indique quand réessayer ; échec |
| 1b | annulation ou refus chez Google | échec |
| 2a | jeton d'identité invalide | refus ; échec |

- **Pourquoi** :
  - 3c empêche qu'un tiers crée d'abord un compte à mot de passe à cette adresse. 3a passe avant :
    seul le titulaire vérifié apprend que le compte existe.
  - 3d empêche qu'une adresse réattribuée ouvre le compte de l'ancien titulaire ; le refus ne dit
    rien, car le titulaire actuel n'est pas forcément celui du compte.
  - Un compte à mot de passe déjà utilisé avec Google avant la bascule tombe dans 3c : la
    personne se connecte avec son mot de passe ou le réinitialise (UC4).
  - Le nom n'est pas recopié : un nom changé par UC11 serait écrasé (le front l'écrase
    aujourd'hui).
- **Données** : identifiant Google, adresse, nom et photo, jusqu'à l'effacement (T1) ; aucun jeton
  Google gardé ; compteurs (T5) ; demande d'assistance après 3d (adresse, message) : finalité et
  durée à fixer au registre.
- **Échange avec Google** : le client obtient le jeton d'identité et l'envoie ; `user-service`
  émet le `nonce` (usage unique, 5 minutes) (ADR-0002, question 3).
- **Questions ouvertes** :
  - relier Google à un compte à mot de passe, quand l'adresse sera vérifiée (tâche Linear) ;
  - procédure de l'exploitant après 3d : même personne sur un nouveau compte Google, ou nouveau
    titulaire de l'adresse (tâche Linear) ;
  - un refus là où une première connexion réussit d'habitude laisse encore deviner un compte.

## UC4 — Réinitialiser un mot de passe oublié (prévu)

| | |
|---|---|
| Acteurs | Visiteur ; service d'e-mail |
| Intérêts | Visiteur : retrouver l'accès ; IADAF : seul le titulaire de l'adresse change le mot de passe, un voleur perd l'accès |
| Garantie minimale | mot de passe inchangé ; la réponse ne dit pas si l'adresse a un compte |
| Succès | nouveau mot de passe ; adresse vérifiée ; toutes les sessions révoquées ; plus aucun lien utilisable ; e-mail d'alerte tenté |

1. Le visiteur saisit son adresse e-mail.
2. Le système répond le même message et envoie au compte à mot de passe, vérifié ou non, un
   lien (durée : § Conservation), qui annule les précédents.
3. Le visiteur ouvre le lien et choisit un nouveau mot de passe.
4. Le système consomme le lien, enregistre le mot de passe, marque l'adresse vérifiée et révoque
   toutes les sessions.
5. Le système envoie l'e-mail d'alerte.

| Ext. | Si | Alors |
|---|---|---|
| 2a | trop de demandes (IP ou adresse) | refus, indique quand réessayer ; échec |
| 2b | adresse sans compte, ou compte Google seul | même message, même temps, rien n'est envoyé ; échec |
| 4a | lien inconnu, expiré ou déjà utilisé | refus, nouvelle demande proposée ; échec |
| 4b | mot de passe hors règles | refus ; retour à 3 |
| 4c | trop de tentatives (IP) | refus, indique quand réessayer ; échec |
| 5a | l'e-mail d'alerte échoue | échec journalisé ; succès |

- **Règles** :
  - le lien n'est stocké que sous forme d'empreinte et ne sert qu'une fois ;
  - un compte non vérifié reçoit aussi le lien : sans cela, un tiers inscrit à l'adresse d'un
    autre la bloquerait ; le lien ne sert qu'au titulaire de la boîte, et son usage vérifie
    l'adresse (ISM-164) ;
  - e-mails de réinitialisation et d'alerte sans le nom si l'adresse n'était pas vérifiée à la
    demande : ce nom, choisi par qui s'est inscrit, n'irait pas dans la boîte d'un autre.
- **Données** : adresse, et nom si l'adresse était vérifiée, transmis au service d'e-mail (T1) ; lien (T1) ; compteurs (T5).

## UC7 — Effacer son compte (prévu)

| | |
|---|---|
| Acteurs | Utilisateur ; Google, pour un compte sans mot de passe ; exploitant, alerté si le second passage échoue (7a) |
| Précondition | session ouverte |
| Intérêts (utilisateur) | données effacées (RGPD, art. 17) |
| Intérêts (IADAF) | jamais de succès annoncé à tort ; une session volée ne suffit pas ; registre des ventes gardé (loi) |
| Garantie minimale | compte gardé, aucun succès annoncé ; après le pas 2, effacement partiel possible ; les sessions ne se renouvellent plus |
| Succès | données des services, compte, droits aux packs et prospection effacés ; identifiant au journal des effacements ; second passage programmé |

1. L'utilisateur demande l'effacement et prouve son identité.
2. Le système vérifie la preuve (règle ci-dessous).
3. Le système supprime les jetons de rafraîchissement du compte.
4. Le système efface ses données dans l'assistant, les démarches et les documents.
5. Le système supprime, en une transaction, le compte, ses droits aux packs et ses e-mails de
   prospection, et note l'identifiant au journal ; un jeton émis depuis le pas 3 disparaît avec
   le compte.
6. Le système confirme l'effacement.
7. 20 minutes après le pas 5, le système efface de nouveau les données des trois services
   (mécanisme : ADR-0002).

| Ext. | Si | Alors |
|---|---|---|
| 2a | preuve fausse, pas récente ou d'un autre compte | refus, rien n'est effacé ; échec |
| 2b | trop de tentatives pour ce compte | refus sans vérifier, indique quand réessayer ; échec |
| 4a | un service échoue | compte gardé, échec annoncé ; l'utilisateur recommence, les effacements faits se rejouent sans erreur |
| 5a | la transaction échoue | rien n'est supprimé du compte ; comme 4a |
| 7a | le second passage échoue | nouvel essai et alerte à l'exploitant (un e-mail après trois échecs, et la sonde : ADR-0002, question 9) ; si l'échec dure, effacement à la main ; succès pour l'utilisateur |

- **Preuve d'identité** :
  - le mot de passe ressaisi ;
  - sinon, un jeton Google vérifié comme dans UC3, émis il y a moins de 5 minutes, obtenu avec
    `prompt=select_account` et un `nonce` créé par `user-service` pour cette demande
    d'effacement (usage unique ; durée : § Conservation), avec l'identifiant du compte
    connecté ;
  - limite d'essais : § Limitation de débit ;
  - portée : Google ne peut pas exiger son mot de passe ; la preuve arrête une session volée à
    distance, pas une personne devant un appareil resté connecté.
- **Pourquoi 20 minutes** : un jeton d'accès encore valide (15 minutes, plus la tolérance
  d'horloge et les requêtes en cours) peut recréer des données ; le second passage les efface.
- **Relations** : UC9 rejoue les pas 4 et 5 après une restauration.
- **Données effacées** : T1 ; T2 (droits aux packs) ; T3, T3 bis, T4, T6.
- **Données conservées** : registre des ventes, avec l'identifiant de session Stripe seulement
  (T2) ; journal des effacements (T8) ; compte dans les sauvegardes, 14 jours (T8) ; compteurs
  (T5) ; chez Stripe, adresse et identifiant joints aux paiements passés, selon la durée de
  Stripe (T2).
- **Après une restauration** : la commande de rejeu (UC9) révoque toutes les sessions et supprime
  liens et nonces (ADR-0002, question 5).
- **Nouvelle demande après un effacement réussi** : 204 si l'identifiant est au journal des
  effacements (T8), sans demander de preuve (ADR-0002, question 10).

## UC12 — Acheter un pack (prévu)

| | |
|---|---|
| Acteurs | Utilisateur ; Stripe (paiement) ; exploitant, à qui un remboursement est signalé (5c, 6b, 6c) |
| Précondition | session ouverte |
| Intérêts (utilisateur) | accès dès le paiement ; remboursement si payé pour rien |
| Intérêts (IADAF) | aucun accès sans paiement confirmé ; registre exact ; preuve de la renonciation |
| Garantie minimale | aucun accès sans paiement confirmé ; tout paiement confirmé est inscrit au registre |
| Succès | accès au pack ; vente au registre ; achat visible dans l'historique (UC13) |

1. L'utilisateur choisit un pack.
2. L'utilisateur coche la case : accès immédiat, perte du droit de rétractation (Code de la
   consommation, L221-28 13°) et acceptation des CGV.
3. Le système crée la session de paiement Stripe.
4. L'utilisateur paie chez Stripe.
5. Stripe envoie une notification signée.
6. Le système inscrit la vente, puis ouvre l'accès.
7. L'utilisateur accède au pack.

| Ext. | Si | Alors |
|---|---|---|
| 3a | pack inconnu | refus ; échec |
| 3b | case non cochée (vérifié avant 3c) | refus, même si le client l'a laissé passer ; échec |
| 3c | l'utilisateur a déjà ce pack ou le pack « tous » | pas de paiement, renvoi au pack ; succès |
| 3d | Stripe indisponible ou refuse | échec annoncé, rien n'est payé ; échec |
| 4a | abandon ou paiement refusé | rien n'est inscrit ; échec |
| 5a | signature absente ou fausse | rejet ; retour à 5 |
| 5b | session terminée sans paiement | accusé de réception, rien n'est inscrit ; échec |
| 5c | métadonnées inutilisables (pack retiré, par exemple) | vente inscrite (session, montant, pack reçu), pas d'accès, remboursement signalé à l'exploitant, accusé ; échec |
| 5d | notification déjà traitée | rien n'est doublé, accusé ; retour à 7 |
| 6a | l'écriture échoue | erreur, pour que Stripe réessaie ; retour à 5 |
| 6b | compte effacé entre-temps | comme 5c |
| 6c | pack acquis par un paiement parallèle | vente gardée, pas d'accès en double, remboursement signalé à l'exploitant, accusé ; retour à 7 |
| 7a | retour avant la confirmation | « paiement en cours de confirmation » ; après 5c, « pas d'accès, remboursement à venir » |

- **Règles** :
  - le prix vient du catalogue du serveur, jamais de la requête ;
  - la version des CGV et l'heure de la demande vont dans les métadonnées de la session ;
  - les adresses de retour viennent de la configuration, jamais de l'en-tête `Host` ;
  - l'accès n'est ouvert qu'à la notification signée, jamais au retour du navigateur ;
  - la notification arrive sans jeton ; sa signature est vérifiée sur le corps brut ;
  - la vente et l'accès sont clés par la session Stripe (d'où 5d).
- **Données** : adresse, identifiant du compte, version des CGV et heure transmis à Stripe (T2) ;
  droits aux packs jusqu'à l'effacement (T2) ; registre des ventes (T2) ; aucune donnée bancaire
  chez IADAF.
- **Catalogue** : `user-service` possède slug, prix et pièces demandées ; le prix affiché vient
  de sa route publique (ADR-0002, question 4).
- **Questions ouvertes** :
  - paiements différés (`checkout.session.async_payment_succeeded`) non traités ;
  - confirmation de la renonciation sur un support durable (L221-13), et L221-28 1° ou 13°, à
    voir avec le responsable des CGV.
