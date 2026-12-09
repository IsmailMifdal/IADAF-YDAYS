package com.iadaf.demarches.controller;

import com.iadaf.demarches.TestTokens;
import com.iadaf.demarches.dto.DemarcheDTO;
import com.iadaf.demarches.exception.ResourceNotFoundException;
import com.iadaf.demarches.exception.UnauthorizedAccessException;
import com.iadaf.demarches.service.DemarcheService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Contrôleur derrière la sécurité commune ({@code IadafSecurityConfiguration}),
 * chargée par l'{@code @Import} de {@code DemarchesServiceApplication}. Toutes
 * les erreurs sont au format ProblemDetail.
 */
@WebMvcTest(DemarcheController.class)
@ActiveProfiles("test")
class DemarcheControllerSecurityTest {

    private static final String FOLDER = """
            {"titre":"Titre de séjour (ANEF)","typeDemarche":"TITRE_SEJOUR",
             "organismeConcerne":"Préfecture","etapes":["Passeport","Visa"]}""";

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private DemarcheService service;

    @Test
    void packFolderIsEnsured() throws Exception {
        DemarcheDTO dto = new DemarcheDTO();
        dto.setPackSlug("titre-sejour");
        when(service.ensurePackFolder(eq("titre-sejour"), any())).thenReturn(dto);

        mockMvc.perform(put("/demarches/packs/titre-sejour")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON).content(FOLDER))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.packSlug").value("titre-sejour"));
    }

    @Test
    void invalidPackSlugIsABadRequest() throws Exception {
        mockMvc.perform(put("/demarches/packs/NOT_a_slug!")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON).content(FOLDER))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    @Test
    void malformedBodyIsABadRequestNotAServerError() throws Exception {
        mockMvc.perform(put("/demarches/packs/titre-sejour")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON).content("{not json"))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    @Test
    void packStepIsUpdated() throws Exception {
        when(service.updatePackStep(eq("titre-sejour"), any())).thenReturn(new DemarcheDTO());

        mockMvc.perform(put("/demarches/packs/titre-sejour/etapes")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"titre\":\"Passeport\",\"completee\":true}"))
                .andExpect(status().isOk());
    }

    @Test
    void packStepNeedsAStepName() throws Exception {
        mockMvc.perform(put("/demarches/packs/titre-sejour/etapes")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"completee\":true}"))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    @Test
    void erasureWithoutTheScopeIsForbidden() throws Exception {
        mockMvc.perform(delete("/demarches/me")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isForbidden())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
        verify(service, never()).eraseCurrentUserData();
    }

    @Test
    void erasureWithTheScopeSucceeds() throws Exception {
        when(service.eraseCurrentUserData()).thenReturn(3);

        mockMvc.perform(delete("/demarches/me")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1", "account:erase")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.deletedDemarches").value(3));
    }

    /** Sans jeton : 401 de la sécurité commune, au même format que les autres erreurs. */
    @Test
    void aMissingTokenIsAnUnauthorizedProblem() throws Exception {
        mockMvc.perform(get("/demarches"))
                .andExpect(status().isUnauthorized())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    /** Ressource absente : 404, sans recopier la valeur demandée dans la réponse. */
    @Test
    void aMissingStepIsANotFoundProblemWithoutTheRequestedValue() throws Exception {
        when(service.updatePackStep(eq("titre-sejour"), any()))
                .thenThrow(new ResourceNotFoundException("Étape", "titre", "passeport-of-anna"));

        mockMvc.perform(put("/demarches/packs/titre-sejour/etapes")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"titre\":\"passeport-of-anna\",\"completee\":true}"))
                .andExpect(status().isNotFound())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(jsonPath("$.status").value(404))
                .andExpect(content().string(not(containsString("passeport-of-anna"))));
    }

    /**
     * Jeton sans utilisateur (visiteur anonyme) sur une route de compte : 403.
     * Le service est simulé ici ; son refus réel est prouvé par
     * {@code DemarcheServiceIdentityTest}.
     */
    @Test
    void anAnonymousCallerIsAForbiddenProblem() throws Exception {
        when(service.ensurePackFolder(eq("titre-sejour"), any()))
                .thenThrow(new UnauthorizedAccessException("Utilisateur connecté requis"));

        mockMvc.perform(put("/demarches/packs/titre-sejour")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer(null))
                        .contentType(MediaType.APPLICATION_JSON).content(FOLDER))
                .andExpect(status().isForbidden())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(jsonPath("$.status").value(403));
    }

    /** Doublon concurrent : 409, sans le message SQL de la base. */
    @Test
    void aConcurrentDuplicateIsAConflictProblemWithoutSql() throws Exception {
        when(service.ensurePackFolder(eq("titre-sejour"), any()))
                .thenThrow(new DataIntegrityViolationException("duplicate key value violates unique constraint"));

        mockMvc.perform(put("/demarches/packs/titre-sejour")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1"))
                        .contentType(MediaType.APPLICATION_JSON).content(FOLDER))
                .andExpect(status().isConflict())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(jsonPath("$.status").value(409))
                .andExpect(content().string(not(containsString("duplicate key"))));
    }
}
