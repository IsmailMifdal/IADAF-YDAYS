package com.iadaf.security;

import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtClaimNames;
import org.springframework.security.oauth2.jwt.JwtClaimValidator;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.web.client.RestTemplate;

import javax.crypto.SecretKey;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Collection;
import java.util.Objects;

/**
 * Vérificateurs des jetons des services : RS256 de user-service, et HS256 du
 * frontend jusqu'à l'étape 6 de l'ADR-0002 ; chacun limité à un algorithme et
 * à un émetteur :
 * <ul>
 *   <li>{@link #frontend(String)} : HS256 signé par le frontend avec
 *       {@code INTERNAL_JWT_SECRET}, {@code iss=iadaf-frontend} ;</li>
 *   <li>{@link #userService(String, Duration)} : RS256 signé par user-service,
 *       clés lues dans son JWKS, {@code iss=iadaf-user-service}.</li>
 * </ul>
 * Tous deux exigent {@code aud=iadaf-backend}, une expiration ({@code exp}) et
 * un type ({@code typ}) {@code JWT} ou absent : user-service ne doit pas émettre
 * {@code typ=at+jwt}.
 */
final class InternalJwtDecoders {

    /** Émetteur des jetons HS256 du frontend. */
    static final String FRONTEND_ISSUER = "iadaf-frontend";

    /** Émetteur des jetons d'accès RS256 de user-service. */
    static final String USER_SERVICE_ISSUER = "iadaf-user-service";

    /** Audience commune : le backend. */
    static final String AUDIENCE = "iadaf-backend";

    /** HS256 exige une clé d'au moins 256 bits. */
    private static final int MIN_SECRET_BYTES = 32;

    /** Classe utilitaire, sans instance. */
    private InternalJwtDecoders() {
    }

    /**
     * Vérificateur des jetons du frontend.
     *
     * @param secret {@code INTERNAL_JWT_SECRET}, au moins 32 octets en UTF-8
     * @return un vérificateur HS256 seulement
     * @throws IllegalStateException si le secret manque ou est trop court
     */
    static JwtDecoder frontend(String secret) {
        NimbusJwtDecoder decoder = NimbusJwtDecoder.withSecretKey(key(secret))
                .macAlgorithm(MacAlgorithm.HS256)
                .build();
        decoder.setJwtValidator(validator(FRONTEND_ISSUER));
        return decoder;
    }

    /**
     * Vérificateur des jetons d'accès de user-service. Le JWKS est lu au premier
     * jeton, puis relu pour un {@code kid} inconnu : le service démarre même si
     * user-service est arrêté. Chaque {@code kid} inconnu relit le JWKS, sans
     * limite de débit : la limitation reste à la gateway (ISM-155).
     *
     * @param jwkSetUri adresse du JWKS de user-service
     * @param timeout   délai maximal de connexion, puis entre deux lectures du
     *                  JWKS ; au moins 1 ms (zéro, négatif ou moins d'une
     *                  milliseconde : aucun délai)
     * @return un vérificateur RS256 seulement
     */
    static JwtDecoder userService(String jwkSetUri, Duration timeout) {
        SimpleClientHttpRequestFactory requests = new SimpleClientHttpRequestFactory();
        requests.setConnectTimeout(timeout);
        requests.setReadTimeout(timeout);
        NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(jwkSetUri)
                .jwsAlgorithm(SignatureAlgorithm.RS256)
                .restOperations(new RestTemplate(requests))
                .build();
        decoder.setJwtValidator(validator(USER_SERVICE_ISSUER));
        return decoder;
    }

    /**
     * Clé HMAC tirée du secret partagé.
     *
     * @param secret secret brut, éventuellement {@code null}
     * @return la clé HS256
     * @throws IllegalStateException si le secret fait moins de 32 octets
     */
    private static SecretKey key(String secret) {
        // Pas de trim : le secret doit être identique, octet pour octet, à celui du frontend.
        byte[] bytes = secret == null ? new byte[0] : secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < MIN_SECRET_BYTES) {
            // Refuser de démarrer plutôt que d'accepter des jetons signés avec
            // une clé vide ou devinable.
            throw new IllegalStateException(
                    "INTERNAL_JWT_SECRET manquant ou trop court (32 octets minimum)");
        }
        return new SecretKeySpec(bytes, "HmacSHA256");
    }

    /**
     * Règles communes aux deux vérificateurs.
     *
     * @param issuer seul émetteur accepté
     * @return règles par défaut de Spring (émetteur, type {@code JWT} ou absent,
     *         {@code exp} et {@code nbf} avec 60 s de tolérance), audience, et
     *         expiration obligatoire
     */
    private static OAuth2TokenValidator<Jwt> validator(String issuer) {
        return new DelegatingOAuth2TokenValidator<>(
                JwtValidators.createDefaultWithIssuer(issuer),
                new JwtClaimValidator<Collection<String>>(
                        JwtClaimNames.AUD, aud -> aud != null && aud.contains(AUDIENCE)),
                // Sans cette règle, un jeton sans exp serait valable à vie.
                new JwtClaimValidator<Instant>(JwtClaimNames.EXP, Objects::nonNull));
    }
}
