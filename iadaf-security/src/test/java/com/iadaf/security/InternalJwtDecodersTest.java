package com.iadaf.security;

import com.iadaf.security.TestJwts.JwksServer;
import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JOSEObjectType;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.RemoteKeySourceException;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import com.nimbusds.jwt.SignedJWT;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.security.oauth2.jwt.BadJwtException;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.JwtValidationException;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.time.Duration;

import static com.iadaf.security.InternalJwtDecoders.AUDIENCE;
import static com.iadaf.security.InternalJwtDecoders.FRONTEND_ISSUER;
import static com.iadaf.security.InternalJwtDecoders.USER_SERVICE_ISSUER;
import static com.iadaf.security.TestJwts.SECRET;
import static com.iadaf.security.TestJwts.claims;
import static com.iadaf.security.TestJwts.claimsWithoutExpiry;
import static com.iadaf.security.TestJwts.hs256;
import static com.iadaf.security.TestJwts.rs256;
import static com.iadaf.security.TestJwts.unsigned;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertThrowsExactly;

/**
 * Chaque vérificateur n'accepte qu'un algorithme et qu'un émetteur : c'est ce
 * qui empêche la confusion d'algorithme quand HS256 et RS256 coexistent
 * (ADR-0002, « Deux jetons »).
 */
class InternalJwtDecodersTest {

    /** Expiré au-delà de la tolérance de 60 s des validateurs par défaut de Spring. */
    private static final long EXPIRED = -120;

    /** Expiré, mais encore dans la tolérance de 60 s. */
    private static final long EXPIRED_WITHIN_SKEW = -30;

    /** Délai maximal de lecture du JWKS dans les tests où il n'est pas en cause. */
    private static final Duration TIMEOUT = Duration.ofSeconds(2);

    /** Clé publiée dans le JWKS, comme celle de user-service. */
    private static final RSAKey KEY = TestJwts.rsaKey("key-1");

    /** Même identifiant que {@link #KEY}, autre clé : seule la signature les distingue. */
    private static final RSAKey IMPOSTOR_KEY = TestJwts.rsaKey("key-1");

    /** Identifiant absent du JWKS, comme une clé retirée après rotation. */
    private static final RSAKey UNKNOWN_KEY = TestJwts.rsaKey("key-2");

    /**
     * Vrai si l'une des erreurs de validation de {@code ex} mentionne {@code word},
     * pour prouver que le refus vient de la bonne revendication.
     *
     * @param ex   refus levé par le vérificateur
     * @param word mot attendu dans la description ({@code iss}, {@code aud}, {@code exp claim}, {@code expired})
     * @return {@code true} si l'une des descriptions le contient
     */
    private static boolean mentions(JwtValidationException ex, String word) {
        return ex.getErrors().stream().anyMatch(e -> e.getDescription().contains(word));
    }

    /** Jetons du frontend : HS256, {@code iss=iadaf-frontend}. */
    @Nested
    class Frontend {

        /** Vérificateur testé, avec le secret des tests. */
        private final JwtDecoder decoder = InternalJwtDecoders.frontend(SECRET);

        @Test
        void acceptsAFrontendToken() {
            String token = hs256(SECRET, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", 60, null));

            assertThat(decoder.decode(token).getSubject()).isEqualTo("user-1");
        }

        @Test
        void acceptsATokenExpiredWithinTheClockSkew() {
            String token = hs256(SECRET, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", EXPIRED_WITHIN_SKEW, null));

            assertThat(decoder.decode(token).getSubject()).isEqualTo("user-1");
        }

        @Test
        void refusesTheUserServiceIssuer() {
            String token = hs256(SECRET, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 60, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "iss")).isTrue();
        }

        @Test
        void refusesAnotherAudience() {
            String token = hs256(SECRET, claims(FRONTEND_ISSUER, "another-api", "user-1", 60, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "aud")).isTrue();
        }

        @Test
        void refusesATokenWithoutAudience() {
            String token = hs256(SECRET, claims(FRONTEND_ISSUER, null, "user-1", 60, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "aud")).isTrue();
        }

        @Test
        void refusesAnExpiredToken() {
            String token = hs256(SECRET, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", EXPIRED, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "expired")).isTrue();
        }

        @Test
        void refusesATokenWithoutExpiry() {
            String token = hs256(SECRET, claimsWithoutExpiry(FRONTEND_ISSUER));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "exp claim")).isTrue();
        }

        @Test
        void refusesATokenSignedWithAnotherSecret() {
            String forged = hs256("an-attacker-key-that-is-also-32-bytes-long!!",
                    claims(FRONTEND_ISSUER, AUDIENCE, "victim", 60, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(forged));
        }

        @Test
        void refusesAnRs256TokenEvenWithTheFrontendIssuer() {
            String token = rs256(KEY, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", 60, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(token));
        }

        @Test
        void refusesAnUnsignedToken() {
            String token = unsigned(claims(FRONTEND_ISSUER, AUDIENCE, "user-1", 60, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(token));
        }

        @ParameterizedTest
        @NullSource
        @ValueSource(strings = {"", "0123456789012345678901234567890"})
        void refusesToStartWithAMissingOrShortSecret(String secret) {
            IllegalStateException ex = assertThrows(IllegalStateException.class,
                    () -> InternalJwtDecoders.frontend(secret));
            assertThat(ex).hasMessageContaining("INTERNAL_JWT_SECRET");
        }

        @Test
        void acceptsASecretOfExactly32Bytes() {
            assertThatCode(() -> InternalJwtDecoders.frontend("01234567890123456789012345678901"))
                    .doesNotThrowAnyException();
        }
    }

    /** Jetons d'accès de user-service : RS256, {@code iss=iadaf-user-service}, clés lues dans le JWKS. */
    @Nested
    class UserService {

        /** JWKS local, partagé par les tests de la classe. */
        private static JwksServer jwks;

        /** Vérificateur neuf à chaque test : aucun JWKS mis en cache d'un test à l'autre. */
        private JwtDecoder decoder;

        @BeforeAll
        static void startJwks() throws IOException {
            jwks = JwksServer.start(new JWKSet(KEY));
        }

        @AfterAll
        static void stopJwks() {
            if (jwks != null) {
                jwks.close();
            }
        }

        @BeforeEach
        void newDecoder() {
            jwks.available().set(true);
            jwks.delay().set(Duration.ZERO);
            decoder = InternalJwtDecoders.userService(jwks.uri(), TIMEOUT);
        }

        @Test
        void acceptsAUserServiceToken() {
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));

            assertThat(decoder.decode(token).getSubject()).isEqualTo("user-1");
        }

        /**
         * Un jeton {@code typ=at+jwt} (RFC 9068) est refusé : Spring Security
         * n'accepte que {@code JWT} ou un en-tête absent. user-service ne doit
         * donc pas suivre la RFC 9068 sur ce point (ISM-155).
         */
        @Test
        void refusesAnAtJwtType() throws JOSEException {
            JWSHeader header = new JWSHeader.Builder(JWSAlgorithm.RS256)
                    .keyID(KEY.getKeyID()).type(new JOSEObjectType("at+jwt")).build();
            SignedJWT jwt = new SignedJWT(header, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));
            jwt.sign(new RSASSASigner(KEY));
            String token = jwt.serialize();

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "typ")).isTrue();
        }

        @Test
        void refusesTheFrontendIssuer() {
            String token = rs256(KEY, claims(FRONTEND_ISSUER, AUDIENCE, "user-1", 60, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "iss")).isTrue();
        }

        @Test
        void refusesAnotherAudience() {
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, "another-api", "user-1", 900, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "aud")).isTrue();
        }

        @Test
        void refusesATokenWithoutAudience() {
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, null, "user-1", 900, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "aud")).isTrue();
        }

        @Test
        void refusesAnExpiredToken() {
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", EXPIRED, null));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "expired")).isTrue();
        }

        @Test
        void refusesATokenWithoutExpiry() {
            String token = rs256(KEY, claimsWithoutExpiry(USER_SERVICE_ISSUER));

            JwtValidationException ex = assertThrows(JwtValidationException.class, () -> decoder.decode(token));
            assertThat(mentions(ex, "exp claim")).isTrue();
        }

        @Test
        void refusesAKeyThatIsNotInTheJwks() {
            String forged = rs256(IMPOSTOR_KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "victim", 900, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(forged));
        }

        @Test
        void refusesAnUnknownKeyId() {
            String token = rs256(UNKNOWN_KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(token));
        }

        @Test
        void refusesAnHs256TokenEvenWithTheUserServiceIssuer() {
            String token = hs256(SECRET, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 60, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(token));
        }

        @Test
        void refusesAnUnsignedToken() {
            String token = unsigned(claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));

            assertThrowsExactly(BadJwtException.class, () -> decoder.decode(token));
        }

        @Test
        void startsWhileUserServiceIsDownThenRecovers() {
            jwks.available().set(false);
            JwtDecoder started = InternalJwtDecoders.userService(jwks.uri(), TIMEOUT);
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));

            JwtException ex = assertThrowsExactly(JwtException.class, () -> started.decode(token));
            assertThat(ex).hasCauseInstanceOf(RemoteKeySourceException.class);

            jwks.available().set(true);
            assertThat(started.decode(token).getSubject()).isEqualTo("user-1");
        }

        @Test
        void givesUpOnASlowJwks() {
            jwks.delay().set(Duration.ofMillis(500));
            JwtDecoder impatient = InternalJwtDecoders.userService(jwks.uri(), Duration.ofMillis(100));
            String token = rs256(KEY, claims(USER_SERVICE_ISSUER, AUDIENCE, "user-1", 900, null));

            JwtException ex = assertThrowsExactly(JwtException.class, () -> impatient.decode(token));
            assertThat(ex).hasCauseInstanceOf(RemoteKeySourceException.class)
                    .hasRootCauseInstanceOf(SocketTimeoutException.class);
        }
    }
}
