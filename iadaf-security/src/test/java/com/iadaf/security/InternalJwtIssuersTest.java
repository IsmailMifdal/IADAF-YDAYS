package com.iadaf.security;

import com.iadaf.security.TestJwts.JwksServer;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.AuthenticationServiceException;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.oauth2.jwt.BadJwtException;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import org.springframework.security.oauth2.server.resource.authentication.BearerTokenAuthenticationToken;

import java.io.IOException;
import java.time.Duration;

import static com.iadaf.security.InternalJwtDecoders.AUDIENCE;
import static com.iadaf.security.InternalJwtDecoders.FRONTEND_ISSUER;
import static com.iadaf.security.InternalJwtDecoders.USER_SERVICE_ISSUER;
import static com.iadaf.security.TestJwts.SECRET;
import static com.iadaf.security.TestJwts.claims;
import static com.iadaf.security.TestJwts.hs256;
import static com.iadaf.security.TestJwts.rs256;
import static com.iadaf.security.TestJwts.unsigned;
import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrowsExactly;

/**
 * L'émetteur ({@code iss}) est lu sans être cru : il choisit seulement le
 * vérificateur, qui contrôle ensuite signature, algorithme et revendications
 * (ADR-0002, étape 2). Un émetteur inconnu ou absent est refusé.
 */
class InternalJwtIssuersTest {

    /** Durée de vie d'un jeton valide. */
    private static final long TTL = 60;

    /** Délai maximal de lecture du JWKS, qui n'est pas en cause ici. */
    private static final Duration TIMEOUT = Duration.ofSeconds(2);

    /** Autorité que Spring Security 7 ajoute à tout jeton Bearer. */
    private static final String BEARER = "FACTOR_BEARER";

    /** Clé publiée dans le JWKS, comme celle de user-service. */
    private static final RSAKey KEY = TestJwts.rsaKey("key-1");

    /** Clé absente du JWKS : force une relecture du JWKS. */
    private static final RSAKey UNKNOWN_KEY = TestJwts.rsaKey("key-2");

    /** JWKS de user-service simulé. */
    private static JwksServer jwks;

    /** Gestionnaire testé, tel que le filtre Bearer de Spring l'obtient. */
    private static AuthenticationManager manager;

    /**
     * Démarre le JWKS et construit le résolveur avec les vrais vérificateurs.
     *
     * @throws IOException si le serveur JWKS ne démarre pas
     */
    @BeforeAll
    static void start() throws IOException {
        jwks = JwksServer.start(new JWKSet(KEY));
        manager = InternalJwtIssuers.resolver(
                        InternalJwtDecoders.frontend(SECRET),
                        InternalJwtDecoders.userService(jwks.uri(), TIMEOUT))
                .resolve(new MockHttpServletRequest());
    }

    /** Arrête le JWKS, s'il a démarré. */
    @AfterAll
    static void stop() {
        if (jwks != null) {
            jwks.close();
        }
    }

    /**
     * Authentifie un jeton comme le fait le filtre Bearer.
     *
     * @param token jeton compact
     * @return l'authentification obtenue
     */
    private static Authentication authenticate(String token) {
        return manager.authenticate(new BearerTokenAuthenticationToken(token));
    }

    /**
     * Refus d'un jeton invalide (réponse 401).
     *
     * @param token jeton compact
     * @return l'exception levée, pour vérifier son message ou sa cause
     */
    private static InvalidBearerTokenException refused(String token) {
        return assertThrowsExactly(InvalidBearerTokenException.class, () -> authenticate(token));
    }

    @Test
    void acceptsAFrontendToken() {
        Authentication auth = authenticate(
                hs256(SECRET, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", TTL, "account:erase")));

        assertThat(auth.getName()).isEqualTo("user-1");
        assertThat(auth.getAuthorities()).extracting(GrantedAuthority::getAuthority)
                .containsExactlyInAnyOrder("SCOPE_account:erase", BEARER);
    }

    @Test
    void acceptsAUserServiceToken() {
        Authentication auth = authenticate(
                rs256(KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", TTL, "admin")));

        assertThat(auth.getName()).isEqualTo("user-1");
        assertThat(auth.getAuthorities()).extracting(GrantedAuthority::getAuthority)
                .containsExactlyInAnyOrder("SCOPE_admin", BEARER);
    }

    @Test
    void refusesAnRs256TokenClaimingTheFrontend() {
        InvalidBearerTokenException ex = refused(
                rs256(KEY, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", TTL, null)));

        assertThat(ex).cause().isExactlyInstanceOf(BadJwtException.class);
    }

    @Test
    void refusesAnHs256TokenClaimingUserService() {
        InvalidBearerTokenException ex = refused(
                hs256(SECRET, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", TTL, null)));

        assertThat(ex).cause().isExactlyInstanceOf(BadJwtException.class);
    }

    /**
     * Comparaison exacte : ni casse, ni barre finale, ni espace.
     *
     * @param issuer émetteur inconnu
     */
    @ParameterizedTest
    @ValueSource(strings = {"https://attacker.example", "IADAF-FRONTEND", "iadaf-frontend/", " iadaf-frontend", ""})
    void refusesAnUnknownIssuer(String issuer) {
        InvalidBearerTokenException ex = refused(
                hs256(SECRET, claims(issuer, AUDIENCE, "user-1", TTL, null)));

        assertThat(ex).hasMessage("Invalid issuer");
    }

    @Test
    void refusesAMissingIssuer() {
        InvalidBearerTokenException ex = refused(
                hs256(SECRET, claims(null, AUDIENCE, "user-1", TTL, null)));

        assertThat(ex).hasMessage("Missing issuer");
    }

    @Test
    void refusesAnUnsignedToken() {
        InvalidBearerTokenException ex = refused(
                unsigned(claims(FRONTEND_ISSUER, AUDIENCE, "user-1", TTL, null)));

        assertThat(ex).cause().isExactlyInstanceOf(BadJwtException.class);
    }

    @Test
    void refusesAMalformedToken() {
        refused("not-a-jwt");
    }

    /** Panne de user-service : erreur du serveur, pas jeton invalide. */
    @Test
    void reportsAnUnreachableJwksAsAServiceError() {
        jwks.available().set(false);
        try {
            String token = rs256(UNKNOWN_KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", TTL, null));

            assertThrowsExactly(AuthenticationServiceException.class, () -> authenticate(token));
        } finally {
            jwks.available().set(true);
        }
    }
}
