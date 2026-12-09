package com.iadaf.security;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.PropertySource;
import org.springframework.security.config.ObjectPostProcessor;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.server.resource.web.authentication.BearerTokenAuthenticationFilter;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.AuthenticationEntryPointFailureHandler;

import java.time.Duration;

/**
 * Sécurité commune des services Java, chargée par
 * {@code @Import(IadafSecurityConfiguration.class)} dans chaque service.
 * Toute requête exige un jeton interne valide (HS256 du frontend ou RS256 de
 * user-service, voir {@code InternalJwtIssuers}), sauf le healthcheck,
 * interrogé par Docker et Eureka sans jeton. Les refus et les erreurs des
 * contrôleurs sont au format ProblemDetail.
 * Propriétés : {@code iadaf.security.internal-jwt-secret} et
 * {@code iadaf.security.jwk-set-uri} ; réglages communs dans
 * {@code iadaf-security.properties}.
 */
@Configuration
@EnableWebSecurity
@EnableMethodSecurity
@Import({ApiExceptionHandler.class, ProblemDetailBodyAdvice.class})
@PropertySource("classpath:iadaf-security.properties")
public class IadafSecurityConfiguration {

    /** Délai de connexion au JWKS de user-service, puis entre deux lectures. */
    static final Duration JWK_SET_TIMEOUT = Duration.ofSeconds(3);

    /**
     * Chaîne de filtres : API sans session ni CSRF, jetons des deux émetteurs.
     *
     * @param http      configuration de Spring Security
     * @param secret    secret HS256 partagé avec le frontend
     * @param jwkSetUri adresse du JWKS de user-service
     * @return la chaîne de filtres
     * @throws Exception si la configuration échoue
     */
    @Bean
    SecurityFilterChain iadafSecurityFilterChain(HttpSecurity http,
            @Value("${iadaf.security.internal-jwt-secret:}") String secret,
            @Value("${iadaf.security.jwk-set-uri}") String jwkSetUri) throws Exception {
        ProblemDetailSecurityHandlers handlers = new ProblemDetailSecurityHandlers();
        http
            // Jeton dans l'en-tête Authorization, aucun cookie ni session : le
            // navigateur n'envoie rien de lui-même, donc pas d'attaque CSRF
            // possible (règle Sonar S4502 revue, sans objet ici).
            .csrf(AbstractHttpConfigurer::disable) // NOSONAR java:S4502
            .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/actuator/health", "/actuator/health/**").permitAll()
                .anyRequest().authenticated())
            .oauth2ResourceServer(resourceServer -> resourceServer
                .authenticationManagerResolver(InternalJwtIssuers.resolver(
                        InternalJwtDecoders.frontend(secret),
                        InternalJwtDecoders.userService(jwkSetUri, JWK_SET_TIMEOUT)))
                .authenticationEntryPoint(handlers)
                .accessDeniedHandler(handlers)
                // Spring annonce par défaut des jetons liés à un certificat client : faux ici.
                .protectedResourceMetadata(metadata -> metadata.protectedResourceMetadataCustomizer(
                        builder -> builder.tlsClientCertificateBoundAccessTokens(false)))
                .withObjectPostProcessor(answerOutagesWithProblemDetail(handlers)));
        return http.build();
    }

    /**
     * Par défaut, une panne du JWKS ({@code AuthenticationServiceException})
     * est relancée et finit en 500 ; elle passe ici par {@code handlers}, qui
     * répond 503.
     *
     * @param handlers réponses ProblemDetail de la couche sécurité
     * @return le réglage du filtre Bearer
     */
    private static ObjectPostProcessor<BearerTokenAuthenticationFilter> answerOutagesWithProblemDetail(
            ProblemDetailSecurityHandlers handlers) {
        return new ObjectPostProcessor<>() {
            @Override
            public <O extends BearerTokenAuthenticationFilter> O postProcess(O filter) {
                AuthenticationEntryPointFailureHandler failure = new AuthenticationEntryPointFailureHandler(handlers);
                failure.setRethrowAuthenticationServiceException(false);
                filter.setAuthenticationFailureHandler(failure);
                return filter;
            }
        };
    }
}
