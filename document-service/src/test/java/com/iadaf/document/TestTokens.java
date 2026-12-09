package com.iadaf.document;

import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;

/**
 * Jetons internes signés comme le fait le frontend, pour exercer le vrai
 * décodeur plutôt que de le court-circuiter.
 */
public final class TestTokens {

    /** Identique à {@code iadaf.security.internal-jwt-secret} du profil test. */
    public static final String SECRET = "test-secret-at-least-32-bytes-long-0123456789";

    private TestTokens() {
    }

    /**
     * En-tête {@code Authorization} d'un jeton du frontend valable une minute.
     *
     * @param subject identifiant de l'utilisateur, ou {@code null} pour un visiteur
     * @return la valeur {@code Bearer <jeton>}
     */
    public static String bearer(String subject) {
        return "Bearer " + sign(SECRET, "iadaf-frontend", "iadaf-backend", subject, 60);
    }

    /**
     * Jeton portant un droit supplémentaire, comme {@code account:erase}.
     *
     * @param subject identifiant de l'utilisateur
     * @param scope   droit ajouté au claim {@code scope}
     * @return la valeur {@code Bearer <jeton>}
     */
    public static String bearer(String subject, String scope) {
        return "Bearer " + sign(SECRET, "iadaf-frontend", "iadaf-backend", subject, 60, scope);
    }

    /**
     * Signe un jeton HS256 sans droit supplémentaire.
     *
     * @param secret     clé HS256
     * @param issuer     claim {@code iss}
     * @param audience   claim {@code aud}
     * @param subject    claim {@code sub}
     * @param ttlSeconds durée de validité, en secondes
     * @return le jeton sérialisé
     */
    public static String sign(String secret, String issuer, String audience,
                              String subject, long ttlSeconds) {
        return sign(secret, issuer, audience, subject, ttlSeconds, null);
    }

    /**
     * Signe un jeton HS256.
     *
     * @param secret     clé HS256
     * @param issuer     claim {@code iss}
     * @param audience   claim {@code aud}
     * @param subject    claim {@code sub}
     * @param ttlSeconds durée de validité, en secondes
     * @param scope      claim {@code scope}, ou {@code null}
     * @return le jeton sérialisé
     */
    public static String sign(String secret, String issuer, String audience,
                              String subject, long ttlSeconds, String scope) {
        Instant now = Instant.now();
        JWTClaimsSet claims = new JWTClaimsSet.Builder()
                .claim("scope", scope)
                .issuer(issuer)
                .audience(audience)
                .subject(subject)
                .issueTime(Date.from(now))
                .expirationTime(Date.from(now.plusSeconds(ttlSeconds)))
                .build();
        SignedJWT jwt = new SignedJWT(new JWSHeader(JWSAlgorithm.HS256), claims);
        try {
            jwt.sign(new MACSigner(secret.getBytes(StandardCharsets.UTF_8)));
        } catch (JOSEException e) {
            throw new IllegalStateException(e);
        }
        return jwt.serialize();
    }
}
