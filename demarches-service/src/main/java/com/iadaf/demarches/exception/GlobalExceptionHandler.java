package com.iadaf.demarches.exception;

import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Erreurs métier de demarches-service au format ProblemDetail (RFC 9457) :
 * statut et titre seulement, le message de l'exception peut contenir une
 * valeur envoyée par l'utilisateur ou du SQL. Consulté avant
 * {@code ApiExceptionHandler} du module de sécurité, qui gère les erreurs
 * Spring MVC et répond 500 au reste.
 */
@Order(Ordered.HIGHEST_PRECEDENCE)
@RestControllerAdvice
public class GlobalExceptionHandler {

    /**
     * Démarche, dossier ou étape introuvable.
     *
     * @return le corps ProblemDetail du statut 404
     */
    @ExceptionHandler(ResourceNotFoundException.class)
    public ProblemDetail handleNotFound() {
        return ProblemDetail.forStatus(HttpStatus.NOT_FOUND);
    }

    /**
     * Route de compte appelée sans utilisateur connecté.
     *
     * @return le corps ProblemDetail du statut 403
     */
    @ExceptionHandler(UnauthorizedAccessException.class)
    public ProblemDetail handleUnauthorizedAccess() {
        return ProblemDetail.forStatus(HttpStatus.FORBIDDEN);
    }

    /**
     * Doublon concurrent, typiquement deux créations simultanées du même dossier de pack.
     *
     * @return le corps ProblemDetail du statut 409
     */
    @ExceptionHandler(DataIntegrityViolationException.class)
    public ProblemDetail handleConflict() {
        return ProblemDetail.forStatus(HttpStatus.CONFLICT);
    }
}
