package com.iadaf.demarches.service;

import com.iadaf.demarches.dto.CreateDemarcheRequest;
import com.iadaf.demarches.dto.DemarcheDTO;
import com.iadaf.demarches.dto.EnsurePackFolderRequest;
import com.iadaf.demarches.dto.UpdatePackStepRequest;
import com.iadaf.demarches.dto.UpdateDemarcheRequest;
import com.iadaf.demarches.dto.UpdateStatutRequest;
import com.iadaf.demarches.entity.Demarche;
import com.iadaf.demarches.entity.EtapeDemarche;
import com.iadaf.demarches.enums.PrioriteDemarche;
import com.iadaf.demarches.enums.StatutDemarche;
import com.iadaf.demarches.enums.TypeDemarche;
import com.iadaf.demarches.exception.ResourceNotFoundException;
import com.iadaf.demarches.exception.UnauthorizedAccessException;
import com.iadaf.demarches.mapper.DemarcheMapper;
import com.iadaf.demarches.repository.DemarcheRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Slf4j
@Transactional
public class DemarcheService {

    private final DemarcheRepository demarcheRepository;
    private final DemarcheMapper demarcheMapper;

    /**
     * Identifiant de l'utilisateur courant, qui cloisonne les démarches.
     *
     * <p>C'est le sujet du jeton interne (HS256 du frontend ou RS256 de
     * user-service) vérifié par {@code IadafSecurityConfiguration}. Aucune
     * autre source n'est acceptée : l'ancien repli sur l'en-tête
     * {@code X-User-Id}, que n'importe quel appelant pouvait forger, a été
     * supprimé. Un jeton anonyme (sans sujet) est refusé.
     */
    private String getUserIdFromToken() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null && authentication.getPrincipal() instanceof Jwt jwt
                && jwt.getSubject() != null && !jwt.getSubject().isBlank()) {
            return jwt.getSubject();
        }
        throw new UnauthorizedAccessException("Utilisateur connecté requis");
    }

    public DemarcheDTO createDemarche(CreateDemarcheRequest request) {
        String userId = getUserIdFromToken();
        log.info("Création d'une nouvelle démarche pour l'utilisateur: {}", userId);
        
        Demarche demarche = demarcheMapper.toEntity(request, userId);
        Demarche savedDemarche = demarcheRepository.save(demarche);
        
        log.info("Démarche créée avec succès avec ID: {}", savedDemarche.getId());
        return demarcheMapper.toDTO(savedDemarche);
    }

    @Transactional(readOnly = true)
    public List<DemarcheDTO> getAllDemarches() {
        String userId = getUserIdFromToken();
        log.info("Récupération de toutes les démarches pour l'utilisateur: {}", userId);
        
        return demarcheRepository.findByUserIdAndActiveTrue(userId)
                .stream()
                .map(demarcheMapper::toDTO)
                .collect(Collectors.toList());
    }

    /**
     * Dossier de suivi d'un pack : le renvoie s'il existe, le crée sinon.
     *
     * <p>Idempotent — le frontend l'appelle à chaque affichage des dossiers
     * pour chaque pack débloqué, ce qui répare un dossier manquant (service
     * indisponible au moment de l'achat, par exemple) sans dépendre du
     * webhook de paiement.
     */
    public DemarcheDTO ensurePackFolder(String packSlug, EnsurePackFolderRequest request) {
        String userId = getUserIdFromToken();

        return demarcheRepository.findByUserIdAndPackSlug(userId, packSlug)
                .map(demarcheMapper::toDTO)
                .orElseGet(() -> {
                    Demarche demarche = new Demarche();
                    demarche.setTitre(request.getTitre());
                    demarche.setTypeDemarche(request.getTypeDemarche());
                    demarche.setOrganismeConcerne(request.getOrganismeConcerne());
                    demarche.setStatut(StatutDemarche.EN_ATTENTE);
                    demarche.setPriorite(PrioriteDemarche.MOYENNE);
                    demarche.setUserId(userId);
                    demarche.setPackSlug(packSlug);
                    demarche.setActive(true);
                    demarche.setDateDebut(LocalDate.now());

                    List<String> etapes = request.getEtapes();
                    for (int i = 0; i < etapes.size(); i++) {
                        EtapeDemarche etape = new EtapeDemarche();
                        etape.setTitre(etapes.get(i));
                        etape.setOrdre(i + 1);
                        etape.setCompletee(false);
                        etape.setDemarche(demarche);
                        demarche.getEtapes().add(etape);
                    }

                    log.info("Création du dossier du pack {} pour l'utilisateur {}", packSlug, userId);
                    return demarcheMapper.toDTO(demarcheRepository.save(demarche));
                });
    }

    /**
     * Coche ou décoche l'étape d'un dossier de pack — appelé quand une pièce
     * est déposée ou retirée. Le premier dépôt fait passer le dossier
     * « en attente » à « en cours ».
     */
    public DemarcheDTO updatePackStep(String packSlug, UpdatePackStepRequest request) {
        String userId = getUserIdFromToken();
        Demarche demarche = demarcheRepository.findByUserIdAndPackSlug(userId, packSlug)
                .orElseThrow(() -> new ResourceNotFoundException("Dossier", "pack", packSlug));

        EtapeDemarche etape = demarche.getEtapes().stream()
                .filter(e -> e.getTitre().equals(request.getTitre()))
                .findFirst()
                .orElseThrow(() -> new ResourceNotFoundException("Étape", "titre", request.getTitre()));

        etape.setCompletee(request.getCompletee());
        etape.setDateCompletion(request.getCompletee() ? LocalDate.now() : null);
        if (request.getCompletee() && demarche.getStatut() == StatutDemarche.EN_ATTENTE) {
            demarche.setStatut(StatutDemarche.EN_COURS);
        }
        return demarcheMapper.toDTO(demarcheRepository.save(demarche));
    }

    /**
     * Efface définitivement toutes les démarches du compte, y compris celles
     * supprimées « en douce » (active=false) : droit à l'effacement (RGPD,
     * art. 17), appelé par le frontend à la suppression du compte.
     */
    public int eraseCurrentUserData() {
        String userId = getUserIdFromToken();
        int deleted = demarcheRepository.deleteAllByUserId(userId);
        log.info("Effacement de {} démarche(s) pour un compte supprimé", deleted);
        return deleted;
    }

    @Transactional(readOnly = true)
    public DemarcheDTO getDemarcheById(Long id) {
        String userId = getUserIdFromToken();
        log.info("Récupération de la démarche avec ID: {} pour l'utilisateur: {}", id, userId);
        
        Demarche demarche = demarcheRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Démarche", "id", id));
        
        return demarcheMapper.toDTO(demarche);
    }

    public DemarcheDTO updateDemarche(Long id, UpdateDemarcheRequest request) {
        String userId = getUserIdFromToken();
        log.info("Mise à jour de la démarche avec ID: {} pour l'utilisateur: {}", id, userId);
        
        Demarche demarche = demarcheRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Démarche", "id", id));
        
        demarcheMapper.updateEntity(demarche, request);
        Demarche updatedDemarche = demarcheRepository.save(demarche);
        
        log.info("Démarche mise à jour avec succès avec ID: {}", updatedDemarche.getId());
        return demarcheMapper.toDTO(updatedDemarche);
    }

    public void deleteDemarche(Long id) {
        String userId = getUserIdFromToken();
        log.info("Suppression (soft delete) de la démarche avec ID: {} pour l'utilisateur: {}", id, userId);
        
        Demarche demarche = demarcheRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Démarche", "id", id));
        
        demarche.setActive(false);
        demarcheRepository.save(demarche);
        
        log.info("Démarche supprimée avec succès avec ID: {}", id);
    }

    @Transactional(readOnly = true)
    public List<DemarcheDTO> getDemarchesByStatut(StatutDemarche statut) {
        String userId = getUserIdFromToken();
        log.info("Récupération des démarches par statut: {} pour l'utilisateur: {}", statut, userId);
        
        return demarcheRepository.findByUserIdAndStatutAndActiveTrue(userId, statut)
                .stream()
                .map(demarcheMapper::toDTO)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public List<DemarcheDTO> getDemarchesByType(TypeDemarche type) {
        String userId = getUserIdFromToken();
        log.info("Récupération des démarches par type: {} pour l'utilisateur: {}", type, userId);
        
        return demarcheRepository.findByUserIdAndTypeDemarcheAndActiveTrue(userId, type)
                .stream()
                .map(demarcheMapper::toDTO)
                .collect(Collectors.toList());
    }

    public DemarcheDTO updateStatut(Long id, UpdateStatutRequest request) {
        String userId = getUserIdFromToken();
        log.info("Mise à jour du statut de la démarche avec ID: {} pour l'utilisateur: {}", id, userId);
        
        Demarche demarche = demarcheRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Démarche", "id", id));
        
        demarche.setStatut(request.getStatut());
        
        if (request.getStatut() == StatutDemarche.TERMINEE && demarche.getDateFin() == null) {
            demarche.setDateFin(LocalDate.now());
        }
        
        Demarche updatedDemarche = demarcheRepository.save(demarche);
        
        log.info("Statut de la démarche mis à jour avec succès avec ID: {}", updatedDemarche.getId());
        return demarcheMapper.toDTO(updatedDemarche);
    }

    @Transactional(readOnly = true)
    public List<DemarcheDTO> getOverdueDemarches() {
        String userId = getUserIdFromToken();
        log.info("Récupération des démarches en retard pour l'utilisateur: {}", userId);
        
        LocalDate today = LocalDate.now();
        return demarcheRepository.findOverdueDemarches(userId, today)
                .stream()
                .map(demarcheMapper::toDTO)
                .collect(Collectors.toList());
    }
}
