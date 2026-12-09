package com.iadaf.security;

import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;

/**
 * Erreurs des contrôleurs au format ProblemDetail (RFC 9457), communes aux
 * services Java : les erreurs Spring MVC (400, 404, 405…) par la classe mère,
 * et 500 sans détail pour une erreur imprévue.
 * Ce handler a la priorité la plus basse ({@code Ordered.LOWEST_PRECEDENCE}).
 * Un handler métier sans {@code @Order} serait à égalité, et l'ordre
 * d'enregistrement déciderait : le handler métier d'un service (404, 409,
 * 413…) déclare donc un ordre plus fort, par exemple
 * {@code @Order(Ordered.HIGHEST_PRECEDENCE)}, et ne gère jamais
 * {@code Exception}. Les exceptions métier passent par le handler métier du
 * service, pas par {@code @ResponseStatus}, que la réponse 500 ci-dessous
 * masquerait. Le {@code detail} et l'{@code instance} de tout corps
 * ProblemDetail sont retirés ({@link ProblemDetailBodyAdvice}) : un message
 * pour l'utilisateur passe par le statut, ou par une propriété portant un code
 * que le front traduit.
 */
@RestControllerAdvice
public class ApiExceptionHandler extends ResponseEntityExceptionHandler {

    /**
     * Laisse un refus de droit ({@code @PreAuthorize}) ou un échec
     * d'authentification remonter à la couche sécurité : 403 ou 401 avec
     * {@code WWW-Authenticate}, ou 503 si l'authentification est en panne.
     *
     * @param exception refus de droit ou échec d'authentification levé par le contrôleur
     * @throws RuntimeException toujours, la même instance
     */
    @ExceptionHandler({AccessDeniedException.class, AuthenticationException.class})
    public void rethrowSecurityRefusal(RuntimeException exception) {
        throw exception;
    }

    /**
     * Répond 500 sans rien dire de la cause, qui part dans les journaux.
     *
     * @param exception erreur imprévue
     * @return le corps ProblemDetail du statut 500
     */
    @ExceptionHandler(Exception.class)
    public ProblemDetail handleUnexpected(Exception exception) {
        logger.error("Unexpected error", exception);
        return ProblemDetail.forStatus(HttpStatus.INTERNAL_SERVER_ERROR);
    }
}
