package com.iadaf.security;

import com.iadaf.security.TestJwts.JwksServer;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import jakarta.servlet.Filter;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.skyscreamer.jsonassert.JSONAssert;
import org.skyscreamer.jsonassert.JSONCompareMode;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.web.ErrorProperties;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.junit.jupiter.web.SpringJUnitWebConfig;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.RequestBuilder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import java.io.IOException;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Configuration commune importée par chaque service : jetons des deux
 * émetteurs, refus au format ProblemDetail, droits sur les méthodes, et
 * healthcheck ouvert. La chaîne de filtres complète tourne ici, avec un JWKS
 * local à la place de user-service.
 */
@SpringJUnitWebConfig(IadafSecurityConfigurationTest.TestApp.class)
class IadafSecurityConfigurationTest {

    /** Clé publiée dans le JWKS local, comme celle de user-service. */
    private static final RSAKey PUBLISHED_KEY = TestJwts.rsaKey("published");

    /** Clé absente du JWKS : son jeton force une relecture du JWKS. */
    private static final RSAKey UNPUBLISHED_KEY = TestJwts.rsaKey("unpublished");

    /** JWKS local, démarré une fois pour la classe. */
    private static final JwksServer JWKS = startJwks();

    /** Service factice qui importe la configuration, comme un vrai service. */
    @Configuration
    @EnableWebMvc
    @Import({IadafSecurityConfiguration.class, TestController.class})
    static class TestApp {
    }

    /** Une route par règle à vérifier. */
    @RestController
    static class TestController {

        @GetMapping("/actuator/health")
        String health() {
            return "UP";
        }

        @GetMapping("/actuator/health/liveness")
        String liveness() {
            return "UP";
        }

        @GetMapping("/items")
        String items() {
            return "items";
        }

        @GetMapping("/items/{id}")
        String item(@PathVariable long id) {
            return "item";
        }

        @PostMapping("/items")
        String create() {
            return "created";
        }

        @GetMapping("/admin")
        @PreAuthorize("hasAuthority('SCOPE_admin')")
        String admin() {
            return "admin";
        }

        @GetMapping("/boom")
        String boom() {
            throw new IllegalStateException("boom");
        }
    }

    /** Contexte du service factice. */
    @Autowired
    private WebApplicationContext context;

    /** Requêtes envoyées à travers la chaîne de filtres de sécurité. */
    private MockMvc mvc;

    /**
     * Démarre le JWKS local.
     *
     * @return le serveur démarré
     */
    private static JwksServer startJwks() {
        try {
            return JwksServer.start(new JWKSet(List.of(PUBLISHED_KEY)));
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    /**
     * Propriétés lues par la configuration, comme dans l'{@code application.yml} d'un service.
     *
     * @param registry propriétés du contexte de test
     */
    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        registry.add("iadaf.security.internal-jwt-secret", () -> TestJwts.SECRET);
        registry.add("iadaf.security.jwk-set-uri", JWKS::uri);
    }

    /** Arrête le JWKS local. */
    @AfterAll
    static void stopJwks() {
        JWKS.close();
    }

    /** Chaîne de filtres de sécurité devant MockMvc ; JWKS de nouveau joignable. */
    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context)
                .addFilters(context.getBean("springSecurityFilterChain", Filter.class))
                .build();
        JWKS.available().set(true);
    }

    /**
     * Jeton HS256 valide du frontend.
     *
     * @param scope droits, ou {@code null}
     * @return l'en-tête {@code Authorization}
     */
    private static String frontendToken(String scope) {
        return "Bearer " + TestJwts.hs256(TestJwts.SECRET,
                TestJwts.claims(InternalJwtDecoders.FRONTEND_ISSUER, InternalJwtDecoders.AUDIENCE, "user-1", 300, scope));
    }

    /**
     * Jeton RS256 valide de user-service.
     *
     * @param key clé de signature
     * @return l'en-tête {@code Authorization}
     */
    private static String userServiceToken(RSAKey key) {
        return "Bearer " + TestJwts.rs256(key,
                TestJwts.claims(InternalJwtDecoders.USER_SERVICE_ISSUER, InternalJwtDecoders.AUDIENCE, "user-1", 300, null));
    }

    /**
     * Exécute la requête et vérifie un corps ProblemDetail.
     *
     * @param request requête
     * @param status  statut attendu
     * @return la réponse, pour des vérifications en plus
     * @throws Exception si la requête échoue
     */
    private MockHttpServletResponse assertProblem(RequestBuilder request, int status) throws Exception {
        MockHttpServletResponse response = mvc.perform(request).andReturn().getResponse();
        assertThat(response.getStatus()).isEqualTo(status);
        assertThat(response.getContentType()).isEqualTo(MediaType.APPLICATION_PROBLEM_JSON_VALUE);
        JSONAssert.assertEquals("{\"status\":" + status + "}", response.getContentAsString(), JSONCompareMode.LENIENT);
        return response;
    }

    /**
     * Exécute la requête et renvoie son statut.
     *
     * @param request requête
     * @return le statut HTTP
     * @throws Exception si la requête échoue
     */
    private int status(RequestBuilder request) throws Exception {
        return mvc.perform(request).andReturn().getResponse().getStatus();
    }

    /** Docker et Eureka interrogent le healthcheck sans jeton. */
    @Test
    void opensTheHealthCheckWithoutToken() throws Exception {
        assertThat(status(get("/actuator/health"))).isEqualTo(200);
        assertThat(status(get("/actuator/health/liveness"))).isEqualTo(200);
    }

    /** Seul le healthcheck est ouvert : les autres routes d'actuator exigent un jeton. */
    @Test
    void keepsTheOtherActuatorRoutesClosed() throws Exception {
        assertProblem(get("/actuator/info"), 401);
    }

    @Test
    void answersAMissingTokenWith401() throws Exception {
        MockHttpServletResponse response = assertProblem(get("/items"), 401);

        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE)).startsWith("Bearer");
    }

    @Test
    void acceptsAFrontendToken() throws Exception {
        assertThat(status(get("/items").header(HttpHeaders.AUTHORIZATION, frontendToken(null)))).isEqualTo(200);
    }

    @Test
    void acceptsAUserServiceToken() throws Exception {
        assertThat(status(get("/items").header(HttpHeaders.AUTHORIZATION, userServiceToken(PUBLISHED_KEY))))
                .isEqualTo(200);
    }

    /** Émetteur inconnu, signé avec le bon secret : refusé quand même. */
    @Test
    void refusesAnUnknownIssuerWith401() throws Exception {
        String token = "Bearer " + TestJwts.hs256(TestJwts.SECRET,
                TestJwts.claims("someone-else", InternalJwtDecoders.AUDIENCE, "user-1", 300, null));

        MockHttpServletResponse response = assertProblem(get("/items").header(HttpHeaders.AUTHORIZATION, token), 401);

        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE)).startsWith("Bearer error=\"invalid_token\"");
    }

    @Test
    void acceptsTheRequiredScope() throws Exception {
        assertThat(status(get("/admin").header(HttpHeaders.AUTHORIZATION, frontendToken("admin")))).isEqualTo(200);
    }

    /** {@code @PreAuthorize} actif ; le refus traverse ApiExceptionHandler jusqu'à la couche sécurité. */
    @Test
    void answersAMissingScopeWith403() throws Exception {
        MockHttpServletResponse response = assertProblem(
                get("/admin").header(HttpHeaders.AUTHORIZATION, frontendToken("account:erase")), 403);

        assertThat(response.getHeader(HttpHeaders.WWW_AUTHENTICATE)).startsWith("Bearer error=\"insufficient_scope\"");
    }

    /** user-service en panne : le client doit réessayer, pas se reconnecter. */
    @Test
    void answersAnUnreachableJwksWith503() throws Exception {
        JWKS.available().set(false);

        assertProblem(get("/items").header(HttpHeaders.AUTHORIZATION, userServiceToken(UNPUBLISHED_KEY)), 503);
    }

    /** CSRF coupé : un POST sans jeton reçoit le 401 de l'entry point, pas le 403 du filtre CSRF. */
    @Test
    void answersAPostWithoutTokenWith401() throws Exception {
        assertProblem(post("/items"), 401);
    }

    /** Sans STATELESS, un refus garderait la requête en session pour la rejouer après connexion. */
    @Test
    void createsNoSessionOnARefusal() throws Exception {
        MvcResult result = mvc.perform(get("/items")).andReturn();

        assertThat(result.getRequest().getSession(false)).isNull();
    }

    /** Les jetons ne sont pas liés à un certificat client (RFC 9728, RFC 8705). */
    @Test
    void advertisesTokensNotBoundToACertificate() throws Exception {
        String metadata = mvc.perform(get("/.well-known/oauth-protected-resource"))
                .andReturn().getResponse().getContentAsString();

        JSONAssert.assertEquals("{\"tls_client_certificate_bound_access_tokens\":false}",
                metadata, JSONCompareMode.LENIENT);
    }

    /** ApiExceptionHandler est importé avec la configuration ; sans le chemin dans le corps (ADR-0003 R3). */
    @Test
    void answersControllerErrorsWithProblemDetail() throws Exception {
        MockHttpServletResponse response = assertProblem(
                get("/boom").header(HttpHeaders.AUTHORIZATION, frontendToken(null)), 500);

        JSONAssert.assertEquals("{\"title\":\"Internal Server Error\",\"status\":500}",
                response.getContentAsString(), JSONCompareMode.STRICT);
    }

    /** Ni le chemin ({@code instance}) ni la valeur reçue ({@code detail}) ne reviennent dans le corps (ADR-0003 R3). */
    @Test
    void keepsRequestValuesOutOfErrorBodies() throws Exception {
        MockHttpServletResponse response = assertProblem(
                get("/items/anna-42").header(HttpHeaders.AUTHORIZATION, frontendToken(null)), 400);

        JSONAssert.assertEquals("{\"title\":\"Bad Request\",\"status\":400}",
                response.getContentAsString(), JSONCompareMode.STRICT);
    }

    /**
     * La page {@code /error} de Spring Boot ne renvoie pas le chemin brut (ADR-0003 R3).
     * Vérifie la valeur liée sous {@code spring.web.error}, la clé de Spring Boot 4
     * (l'ancienne {@code server.error} y est dépréciée).
     */
    @Test
    void hidesThePathOnTheErrorPage() {
        ErrorProperties error = Binder.get(context.getEnvironment())
                .bindOrCreate("spring.web.error", ErrorProperties.class);

        assertThat(error.getIncludePath()).isEqualTo(ErrorProperties.IncludeAttribute.NEVER);
    }
}
