package com.iadaf.security;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.http.converter.json.JacksonJsonHttpMessageConverter;
import org.springframework.http.server.ServletServerHttpResponse;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authentication.AuthenticationServiceException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.oauth2.server.resource.web.BearerTokenAuthenticationEntryPoint;
import org.springframework.security.oauth2.server.resource.web.access.BearerTokenAccessDeniedHandler;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.security.web.access.AccessDeniedHandler;

import java.io.IOException;

/**
 * Refus de la couche sécurité au format ProblemDetail (RFC 9457) : 400 ou 401
 * selon l'erreur Bearer, 403 sans le droit requis, 503 si user-service ne
 * répond pas.
 * Le corps ne contient que le statut et son titre ; pour 400, 401 et 403, les
 * gestionnaires Bearer de Spring posent le statut et l'en-tête
 * {@code WWW-Authenticate}.
 */
final class ProblemDetailSecurityHandlers implements AuthenticationEntryPoint, AccessDeniedHandler {

    /** Journal des pannes ; les jetons refusés n'y vont pas. */
    private static final Logger log = LoggerFactory.getLogger(ProblemDetailSecurityHandlers.class);

    /** Pose le statut de l'erreur Bearer (400 ou 401) et {@code WWW-Authenticate} (RFC 6750, RFC 9728). */
    private final BearerTokenAuthenticationEntryPoint bearerEntryPoint = new BearerTokenAuthenticationEntryPoint();

    /** Pose 403 et {@code WWW-Authenticate} ({@code insufficient_scope}). */
    private final BearerTokenAccessDeniedHandler bearerAccessDenied = new BearerTokenAccessDeniedHandler();

    /** Même sérialisation que les réponses ProblemDetail de Spring MVC. */
    private final JacksonJsonHttpMessageConverter json = new JacksonJsonHttpMessageConverter();

    /**
     * Répond à une requête non authentifiée.
     *
     * @param request   requête refusée
     * @param response  réponse à écrire
     * @param exception cause du refus ; {@link AuthenticationServiceException}
     *                  signale une panne (JWKS injoignable), pas un jeton invalide ;
     *                  elle est journalisée en WARN, sans le jeton
     * @throws IOException si l'écriture de la réponse échoue
     */
    @Override
    public void commence(HttpServletRequest request, HttpServletResponse response,
                         AuthenticationException exception) throws IOException {
        if (exception instanceof AuthenticationServiceException) {
            // Le client doit réessayer, pas se reconnecter ; l'exploitant doit le savoir.
            log.warn("Token verification unavailable: {}", exception.getMessage());
            response.setStatus(HttpStatus.SERVICE_UNAVAILABLE.value());
        } else {
            bearerEntryPoint.commence(request, response, exception);
        }
        writeProblem(response);
    }

    /**
     * Répond à une requête authentifiée qui n'a pas le droit requis.
     *
     * @param request   requête refusée
     * @param response  réponse à écrire
     * @param exception cause du refus
     * @throws IOException si l'écriture de la réponse échoue
     */
    @Override
    public void handle(HttpServletRequest request, HttpServletResponse response,
                       AccessDeniedException exception) throws IOException {
        bearerAccessDenied.handle(request, response, exception);
        writeProblem(response);
    }

    /**
     * Écrit le corps ProblemDetail du statut déjà posé : statut et titre
     * seulement. Le motif d'un refus Bearer (400, 401 sur jeton invalide, 403)
     * est déjà dans {@code WWW-Authenticate} ; un jeton absent ou une panne
     * (503) n'en ont pas. Ni {@code instance} ni {@code detail}, comme les
     * corps de Spring MVC (voir {@link ProblemDetailBodyAdvice}).
     *
     * @param response réponse dont le statut est posé
     * @throws IOException si l'écriture échoue
     */
    private void writeProblem(HttpServletResponse response) throws IOException {
        json.write(ProblemDetail.forStatus(response.getStatus()),
                MediaType.APPLICATION_PROBLEM_JSON, new ServletServerHttpResponse(response));
    }
}
