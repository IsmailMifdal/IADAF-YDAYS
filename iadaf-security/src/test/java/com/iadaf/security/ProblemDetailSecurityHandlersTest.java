package com.iadaf.security;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.skyscreamer.jsonassert.JSONAssert;
import org.skyscreamer.jsonassert.JSONCompareMode;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authentication.AuthenticationServiceException;
import org.springframework.security.authentication.InsufficientAuthenticationException;
import org.springframework.security.authentication.InternalAuthenticationServiceException;
import org.springframework.security.oauth2.core.OAuth2AuthenticationException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.BearerTokenErrors;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Refus de la couche sécurité au format ProblemDetail (RFC 9457), sans détail
 * dans le corps. Pour 400, 401 et 403, l'en-tête {@code WWW-Authenticate} de
 * Spring (RFC 6750, RFC 9728) est conservé ; il porte le motif du refus, sauf
 * quand le jeton est absent.
 */
@ExtendWith(OutputCaptureExtension.class)
class ProblemDetailSecurityHandlersTest {

    /** Motif du refus : absent du corps, présent dans {@code WWW-Authenticate}. */
    private static final String INTERNAL_REASON = "Invalid issuer";

    /** Gestionnaires testés. */
    private final ProblemDetailSecurityHandlers handlers = new ProblemDetailSecurityHandlers();

    /** Requête vers une route protégée. */
    private final MockHttpServletRequest request = new MockHttpServletRequest("GET", "/demarches/42");

    /** Réponse écrite par les gestionnaires. */
    private final MockHttpServletResponse response = new MockHttpServletResponse();

    /**
     * Vérifie le statut, le type de contenu et le corps exact.
     *
     * @param status statut attendu
     * @param title  titre attendu (phrase standard du statut)
     * @throws Exception si le corps n'est pas du JSON
     */
    private void assertProblem(int status, String title) throws Exception {
        assertThat(response.getStatus()).isEqualTo(status);
        assertThat(response.getContentType()).isEqualTo(MediaType.APPLICATION_PROBLEM_JSON_VALUE);
        JSONAssert.assertEquals(
                "{\"title\":\"" + title + "\",\"status\":" + status + "}",
                response.getContentAsString(), JSONCompareMode.STRICT);
    }

    @Test
    void answersAnInvalidTokenWith401() throws Exception {
        handlers.commence(request, response, new InvalidBearerTokenException(INTERNAL_REASON));

        assertProblem(401, "Unauthorized");
        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE))
                .startsWith("Bearer error=\"invalid_token\"")
                .contains("error_description=\"" + INTERNAL_REASON + "\"");
    }

    @Test
    void answersAMissingTokenWith401() throws Exception {
        handlers.commence(request, response,
                new InsufficientAuthenticationException("Full authentication is required"));

        assertProblem(401, "Unauthorized");
        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE))
                .startsWith("Bearer")
                .doesNotContain("error=");
    }

    /** Requête Bearer mal formée (deux jetons, par exemple) : 400, pas 401. */
    @Test
    void answersAMalformedRequestWith400() throws Exception {
        handlers.commence(request, response,
                new OAuth2AuthenticationException(BearerTokenErrors.invalidRequest("Found multiple bearer tokens")));

        assertProblem(400, "Bad Request");
        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE))
                .startsWith("Bearer error=\"invalid_request\"");
    }

    /** Panne de user-service : le client doit réessayer, pas se reconnecter. */
    @Test
    void answersAnUnreachableJwksWith503() throws Exception {
        handlers.commence(request, response, new AuthenticationServiceException("JWKS unreachable"));

        assertProblem(503, "Service Unavailable");
        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE)).isNull();
    }

    /** Sans trace, chaque jeton RS256 recevrait 503 sans que l'exploitant sache pourquoi. */
    @Test
    void logsAnOutageAsAWarning(CapturedOutput output) throws Exception {
        handlers.commence(request, response, new AuthenticationServiceException("JWKS unreachable"));

        assertThat(output).containsPattern("WARN .*Token verification unavailable: JWKS unreachable");
    }

    /** Un jeton refusé n'est pas journalisé : un client ne doit pas pouvoir remplir les journaux. */
    @Test
    void doesNotLogARefusedToken(CapturedOutput output) throws Exception {
        handlers.commence(request, response, new InvalidBearerTokenException(INTERNAL_REASON));

        assertThat(output.getAll()).isEmpty();
    }

    @Test
    void answersAServiceErrorSubclassWith503() throws Exception {
        handlers.commence(request, response, new InternalAuthenticationServiceException("JWKS unreachable"));

        assertProblem(503, "Service Unavailable");
    }

    @Test
    void answersAMissingScopeWith403() throws Exception {
        Jwt jwt = Jwt.withTokenValue("token").header("alg", "RS256").subject("user-1").build();
        request.setUserPrincipal(new JwtAuthenticationToken(jwt));

        handlers.handle(request, response, new AccessDeniedException("Access Denied"));

        assertProblem(403, "Forbidden");
        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE))
                .startsWith("Bearer error=\"insufficient_scope\"");
    }
}
