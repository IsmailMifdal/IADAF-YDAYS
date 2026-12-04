package com.iadaf.security;

import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import com.nimbusds.jose.jwk.gen.RSAKeyGenerator;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.PlainJWT;
import com.nimbusds.jwt.SignedJWT;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Date;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Jetons signés comme le font le frontend (HS256) et, à partir de l'étape 3,
 * {@code user-service} (RS256), pour exercer les vrais vérificateurs plutôt que
 * de les court-circuiter.
 */
final class TestJwts {

    /** Secret HS256 des tests : 45 octets, au-dessus du minimum de 32. */
    static final String SECRET = "test-secret-at-least-32-bytes-long-0123456789";

    private TestJwts() {
    }

    /**
     * Revendications d'un jeton.
     *
     * @param issuer     émetteur ({@code iss})
     * @param audience   audience ({@code aud}), ou {@code null} pour l'omettre
     * @param subject    identifiant de l'utilisateur ({@code sub})
     * @param ttlSeconds durée de vie ; négative pour un jeton déjà expiré, dont
     *                   l'émission ({@code iat}) est alors reculée avant l'expiration
     * @param scope      droits ({@code scope}), ou {@code null}
     * @return les revendications
     */
    static JWTClaimsSet claims(String issuer, String audience, String subject,
                               long ttlSeconds, String scope) {
        Instant now = Instant.now();
        Instant expires = now.plusSeconds(ttlSeconds);
        // Spring rejette un jeton dont iat suit exp avant même de vérifier
        // l'expiration : le test passerait pour une autre raison.
        Instant issued = expires.isAfter(now) ? now : expires.minusSeconds(60);
        return new JWTClaimsSet.Builder()
                .issuer(issuer)
                .audience(audience)
                .subject(subject)
                .claim("scope", scope)
                .issueTime(Date.from(issued))
                .expirationTime(Date.from(expires))
                .build();
    }

    /**
     * Revendications valides par ailleurs, mais sans expiration ({@code exp}).
     *
     * @param issuer émetteur ({@code iss})
     * @return les revendications, émises maintenant
     */
    static JWTClaimsSet claimsWithoutExpiry(String issuer) {
        return new JWTClaimsSet.Builder()
                .issuer(issuer)
                .audience(InternalJwtDecoders.AUDIENCE)
                .subject("user-1")
                .issueTime(new Date())
                .build();
    }

    /**
     * Signe en HS256, comme le frontend.
     *
     * @param secret clé partagée
     * @param claims revendications
     * @return le jeton sérialisé
     */
    static String hs256(String secret, JWTClaimsSet claims) {
        try {
            SignedJWT jwt = new SignedJWT(new JWSHeader(JWSAlgorithm.HS256), claims);
            jwt.sign(new MACSigner(secret.getBytes(StandardCharsets.UTF_8)));
            return jwt.serialize();
        } catch (JOSEException e) {
            throw new IllegalStateException(e);
        }
    }

    /**
     * Signe en RS256 avec l'identifiant de clé ({@code kid}) de {@code key}, comme user-service.
     *
     * @param key    clé RSA privée
     * @param claims revendications
     * @return le jeton sérialisé
     */
    static String rs256(RSAKey key, JWTClaimsSet claims) {
        try {
            JWSHeader header = new JWSHeader.Builder(JWSAlgorithm.RS256).keyID(key.getKeyID()).build();
            SignedJWT jwt = new SignedJWT(header, claims);
            jwt.sign(new RSASSASigner(key));
            return jwt.serialize();
        } catch (JOSEException e) {
            throw new IllegalStateException(e);
        }
    }

    /**
     * Jeton non signé ({@code alg=none}), que tout vérificateur doit refuser.
     *
     * @param claims revendications
     * @return le jeton sérialisé, sans signature
     */
    static String unsigned(JWTClaimsSet claims) {
        return new PlainJWT(claims).serialize();
    }

    /**
     * Crée une paire de clés RSA de 2048 bits. Lent (jusqu'à environ 1 s) : à
     * générer une fois par classe de test, dans un champ {@code static}.
     *
     * @param keyId identifiant publié dans le JWKS
     * @return la clé, partie privée comprise
     */
    static RSAKey rsaKey(String keyId) {
        try {
            return new RSAKeyGenerator(2048).keyID(keyId).generate();
        } catch (JOSEException e) {
            throw new IllegalStateException(e);
        }
    }

    /**
     * Serveur JWKS local, arrêté par {@link #close()}. Il peut simuler un
     * user-service en panne (503) ou lent, puis rétabli.
     *
     * @param server    serveur HTTP du JDK démarré sur localhost
     * @param available faux : répond 503
     * @param delay     attente avant chaque réponse
     */
    record JwksServer(HttpServer server, AtomicBoolean available,
                      AtomicReference<Duration> delay) implements AutoCloseable {

        /**
         * Sert les parties publiques de {@code keys} sur {@code /jwks.json}, sur un port libre.
         *
         * @param keys clés publiées
         * @return le serveur démarré
         * @throws IOException si le port ne peut pas être ouvert
         */
        static JwksServer start(JWKSet keys) throws IOException {
            byte[] body = keys.toPublicJWKSet().toString().getBytes(StandardCharsets.UTF_8);
            AtomicBoolean available = new AtomicBoolean(true);
            AtomicReference<Duration> delay = new AtomicReference<>(Duration.ZERO);
            HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
            server.createContext("/jwks.json", exchange -> {
                sleep(delay.get());
                if (!available.get()) {
                    exchange.sendResponseHeaders(503, -1);
                    exchange.close();
                    return;
                }
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                try (OutputStream out = exchange.getResponseBody()) {
                    out.write(body);
                }
            });
            server.start();
            return new JwksServer(server, available, delay);
        }

        /**
         * Attend {@code delay} ; une interruption arrête l'attente et est propagée au thread.
         *
         * @param delay durée d'attente
         */
        private static void sleep(Duration delay) {
            try {
                Thread.sleep(delay.toMillis());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }

        /**
         * Adresse du JWKS servi.
         *
         * @return l'URI complète
         */
        String uri() {
            return "http://127.0.0.1:" + server.getAddress().getPort() + "/jwks.json";
        }

        /** Arrête le serveur sans délai. */
        @Override
        public void close() {
            server.stop(0);
        }
    }
}
