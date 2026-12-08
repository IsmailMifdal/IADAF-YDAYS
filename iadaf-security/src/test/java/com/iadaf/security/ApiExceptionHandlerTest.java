package com.iadaf.security;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.skyscreamer.jsonassert.JSONAssert;
import org.skyscreamer.jsonassert.JSONCompareMode;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.authorization.AuthorizationDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;

/**
 * Erreurs des contrôleurs au format ProblemDetail (RFC 9457) : celles de Spring
 * MVC (400, 404…), et 500 sans détail pour une erreur imprévue. Un refus de
 * droit ou un échec d'authentification remonte à la couche sécurité, et le
 * handler métier d'un service passe avant ce handler commun.
 */
@ExtendWith(OutputCaptureExtension.class)
class ApiExceptionHandlerTest {

    /** Secret qui ne doit jamais sortir dans une réponse. */
    private static final String INTERNAL_REASON = "jdbc:postgresql://db:5432 password=secret";

    /** Refus levé par {@code @PreAuthorize} (Spring Security 7). */
    private static final AccessDeniedException DENIED = new AuthorizationDeniedException("Access Denied");

    /** Échec d'authentification levé dans un contrôleur. */
    private static final AuthenticationException UNAUTHENTICATED = new BadCredentialsException("Bad credentials");

    /** Erreur métier propre à un service (exemple : conflit). */
    static class DomainConflictException extends RuntimeException {
    }

    /** Contrôleur factice : une route par cas d'erreur. */
    @RestController
    static class TestController {

        @GetMapping("/items/{id}")
        String item(@PathVariable long id) {
            return "item " + id;
        }

        @GetMapping("/denied")
        String denied() {
            throw DENIED;
        }

        @GetMapping("/unauthenticated")
        String unauthenticated() {
            throw UNAUTHENTICATED;
        }

        @GetMapping("/boom")
        String boom() {
            throw new IllegalStateException(INTERNAL_REASON);
        }

        @GetMapping("/conflict")
        String conflict() {
            throw new DomainConflictException();
        }
    }

    /** Handler métier d'un service, ordonné avant le handler commun. */
    @RestControllerAdvice
    @Order(Ordered.HIGHEST_PRECEDENCE)
    static class DomainAdvice {

        @ExceptionHandler(DomainConflictException.class)
        ProblemDetail conflict() {
            return ProblemDetail.forStatus(HttpStatus.CONFLICT);
        }
    }

    /** Handler commun déclaré en premier : l'ordre doit venir de {@code @Order}, pas de l'enregistrement. */
    private final MockMvc mvc = MockMvcBuilders.standaloneSetup(new TestController())
            .setControllerAdvice(new ApiExceptionHandler(), new DomainAdvice())
            .build();

    /**
     * Exécute une requête GET et vérifie le statut, le type de contenu et le titre.
     *
     * @param path   route appelée
     * @param status statut attendu
     * @param title  titre attendu (phrase standard du statut)
     * @return le résultat, pour des vérifications en plus
     * @throws Exception si la requête échoue
     */
    private MvcResult assertProblem(String path, int status, String title) throws Exception {
        MvcResult result = mvc.perform(get(path)).andReturn();
        assertThat(result.getResponse().getStatus()).isEqualTo(status);
        assertThat(result.getResponse().getContentType()).isEqualTo(MediaType.APPLICATION_PROBLEM_JSON_VALUE);
        JSONAssert.assertEquals(
                "{\"title\":\"" + title + "\",\"status\":" + status + "}",
                result.getResponse().getContentAsString(), JSONCompareMode.LENIENT);
        return result;
    }

    /** Erreur Spring MVC (paramètre mal typé) : 400 hérité de ResponseEntityExceptionHandler. */
    @Test
    void answersABadParameterWith400() throws Exception {
        assertProblem("/items/abc", 400, "Bad Request");
    }

    @Test
    void answersAnUnknownRouteWith404() throws Exception {
        assertProblem("/unknown", 404, "Not Found");
    }

    /** Pas de corps ici : la couche sécurité répondra 403 avec {@code WWW-Authenticate}. */
    @Test
    void letsAnAccessRefusalReachTheSecurityLayer() {
        assertThatThrownBy(() -> mvc.perform(get("/denied")))
                .cause().isSameAs(DENIED);
    }

    /**
     * Pas de corps ici : la couche sécurité répondra 401, ou 503 pour une
     * {@code AuthenticationServiceException}.
     */
    @Test
    void letsAnAuthenticationFailureReachTheSecurityLayer() {
        assertThatThrownBy(() -> mvc.perform(get("/unauthenticated")))
                .cause().isSameAs(UNAUTHENTICATED);
    }

    /** Corps exact : ni message, ni trace, ni classe de l'exception. */
    @Test
    void answersAnUnexpectedErrorWith500WithoutDetail() throws Exception {
        MvcResult result = assertProblem("/boom", 500, "Internal Server Error");

        JSONAssert.assertEquals(
                "{\"title\":\"Internal Server Error\",\"status\":500,\"instance\":\"/boom\"}",
                result.getResponse().getContentAsString(), JSONCompareMode.STRICT);
    }

    /** Le détail caché au client reste dans les journaux, avec la trace. */
    @Test
    void logsAnUnexpectedError(CapturedOutput output) throws Exception {
        mvc.perform(get("/boom"));

        assertThat(output).contains(INTERNAL_REASON).contains("at com.iadaf.security.ApiExceptionHandlerTest");
    }

    @Test
    void letsAServiceDomainHandlerWin() throws Exception {
        assertProblem("/conflict", 409, "Conflict");
    }
}
