package com.iadaf.document.controller;

import com.iadaf.document.TestTokens;
import com.iadaf.document.dto.DocumentDTO;
import com.iadaf.document.service.DocumentService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockMultipartHttpServletRequestBuilder;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.server.ResponseStatusException;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Contrôleur derrière la sécurité commune ({@code IadafSecurityConfiguration}),
 * chargée par l'{@code @Import} de {@code DocumentServiceApplication}. Toutes
 * les erreurs sont au format ProblemDetail, sans {@code detail} ni valeur de
 * la requête (ADR-0003 R3).
 */
@WebMvcTest(DocumentController.class)
@ActiveProfiles("test")
class DocumentControllerSecurityTest {

    private static final UUID ID = UUID.fromString("00000000-0000-0000-0000-000000000042");

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private DocumentService service;

    /**
     * Dépôt d'une pièce de test sur le pack {@code titre-sejour}.
     *
     * @return la requête multipart, sans jeton
     */
    private static MockMultipartHttpServletRequestBuilder upload() {
        MockMultipartHttpServletRequestBuilder request = multipart("/documents");
        request.file(new MockMultipartFile("file", "passeport.pdf", "application/pdf", "%PDF-1.7".getBytes()));
        request.param("packSlug", "titre-sejour").param("documentType", "Passeport");
        return request;
    }

    /** Pièce renvoyée par le service simulé. */
    private static DocumentDTO stored() {
        return new DocumentDTO(ID, "titre-sejour", "Passeport", "passeport.pdf",
                "application/pdf", 8, OffsetDateTime.parse("2026-12-09T10:00:00Z"));
    }

    /** Jeton du frontend (HS256), vérifié par le vrai décodeur : dépôt accepté. */
    @Test
    void aFrontendTokenCanUpload() throws Exception {
        when(service.upload(eq("titre-sejour"), eq("Passeport"), eq("passeport.pdf"), any())).thenReturn(stored());

        mockMvc.perform(upload().header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.id").value(ID.toString()));
    }

    /**
     * ADR-0002 Q6 : un jeton RS256 de user-service ne dépose pas de pièce. Le
     * décodeur est contourné ; ses refus propres sont prouvés dans le module.
     */
    @Test
    void aUserServiceTokenCannotUpload() throws Exception {
        mockMvc.perform(upload().with(jwt().jwt(token -> token
                        .header("alg", "RS256").issuer("iadaf-user-service").subject("user-1"))))
                .andExpect(status().isForbidden())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
        verify(service, never()).upload(anyString(), anyString(), anyString(), any());
    }

    /** Le refus de Q6 vise le seul dépôt : la lecture reste ouverte au jeton RS256. */
    @Test
    void aUserServiceTokenCanList() throws Exception {
        when(service.list("titre-sejour")).thenReturn(List.of(stored()));

        mockMvc.perform(get("/documents").param("packSlug", "titre-sejour")
                        .with(jwt().jwt(token -> token
                                .header("alg", "RS256").issuer("iadaf-user-service").subject("user-1"))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].id").value(ID.toString()));
    }

    /** Sans jeton : 401 de la sécurité commune, au même format que les autres erreurs. */
    @Test
    void aMissingTokenIsAnUnauthorizedProblem() throws Exception {
        mockMvc.perform(get("/documents").param("packSlug", "titre-sejour"))
                .andExpect(status().isUnauthorized())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    /** Refus du service : le statut reste, la raison ne sort pas du service. */
    @Test
    void aServiceRefusalKeepsItsStatusWithoutItsReason() throws Exception {
        when(service.upload(anyString(), anyString(), anyString(), any())).thenThrow(
                new ResponseStatusException(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Formats acceptés : PDF, JPEG, PNG"));

        mockMvc.perform(upload().header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isUnsupportedMediaType())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(jsonPath("$.status").value(415))
                .andExpect(jsonPath("$.detail").doesNotExist());
    }

    /**
     * Exception de taille dépassée : 413. En production, le résolveur multipart
     * la lève avant le contrôleur ; ce chemin est vérifié en QA sur la stack.
     */
    @Test
    void anOversizedFileIsAPayloadTooLargeProblem() throws Exception {
        when(service.upload(anyString(), anyString(), anyString(), any()))
                .thenThrow(new MaxUploadSizeExceededException(DocumentService.MAX_BYTES));

        mockMvc.perform(upload().header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isPayloadTooLarge())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    /** Formulaire sans fichier : 400, pas 500. */
    @Test
    void aMissingFileIsABadRequestProblem() throws Exception {
        mockMvc.perform(multipart("/documents").param("packSlug", "titre-sejour").param("documentType", "Passeport")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
    }

    /** Identifiant mal formé : 400, sans recopier la valeur reçue. */
    @Test
    void aMalformedIdIsABadRequestProblemWithoutTheValue() throws Exception {
        mockMvc.perform(get("/documents/anna-passport/content")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(content().string(not(containsString("anna-passport"))));
    }

    /** Pièce absente ou d'un autre compte : 404. */
    @Test
    void aMissingDocumentIsANotFoundProblem() throws Exception {
        when(service.download(ID)).thenThrow(new ResponseStatusException(HttpStatus.NOT_FOUND, "Pièce introuvable"));

        mockMvc.perform(get("/documents/{id}/content", ID)
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isNotFound())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(jsonPath("$.instance").doesNotExist());
    }

    /** Contenu altéré : 500 générique, sans l'identifiant de la pièce. */
    @Test
    void aCorruptedDocumentIsAServerErrorProblemWithoutItsId() throws Exception {
        when(service.download(ID)).thenThrow(new IllegalStateException("Empreinte divergente pour la pièce " + ID));

        mockMvc.perform(get("/documents/{id}/content", ID)
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isInternalServerError())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON))
                .andExpect(content().string(not(containsString(ID.toString()))));
    }

    /** Effacement sans le scope {@code account:erase} : 403, le service n'est pas appelé. */
    @Test
    void erasureWithoutTheScopeIsForbidden() throws Exception {
        mockMvc.perform(delete("/documents/me")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1")))
                .andExpect(status().isForbidden())
                .andExpect(content().contentType(MediaType.APPLICATION_PROBLEM_JSON));
        verify(service, never()).eraseCurrentUserData();
    }

    /** Effacement avec le scope : le nombre de pièces effacées est renvoyé. */
    @Test
    void erasureWithTheScopeSucceeds() throws Exception {
        when(service.eraseCurrentUserData()).thenReturn(2);

        mockMvc.perform(delete("/documents/me")
                        .header(HttpHeaders.AUTHORIZATION, TestTokens.bearer("user-1", "account:erase")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.deletedDocuments").value(2));
    }

    /**
     * ADR-0002 : user-service envoie l'effacement avec un jeton RS256. La règle
     * de Q6 ne vise que le dépôt et ne bloque pas {@code /documents/me}.
     */
    @Test
    void aUserServiceTokenWithTheScopeCanErase() throws Exception {
        when(service.eraseCurrentUserData()).thenReturn(1);

        mockMvc.perform(delete("/documents/me")
                        .with(jwt().jwt(token -> token.header("alg", "RS256")
                                        .issuer("iadaf-user-service").subject("user-1"))
                                .authorities(new SimpleGrantedAuthority("SCOPE_account:erase"))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.deletedDocuments").value(1));
    }
}
