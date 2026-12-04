package com.iadaf.security;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.AuthenticationManagerResolver;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationProvider;
import org.springframework.security.oauth2.server.resource.authentication.JwtIssuerAuthenticationManagerResolver;

import java.util.Map;

/**
 * Choisit le vérificateur d'un jeton d'après son émetteur ({@code iss}), lu
 * sans être cru : seul le vérificateur choisi contrôle ensuite la signature,
 * l'algorithme et les revendications (ADR-0002, étape 2). Un émetteur inconnu
 * ou absent est refusé (401).
 */
final class InternalJwtIssuers {

    /** Classe utilitaire, sans instance. */
    private InternalJwtIssuers() {
    }

    /**
     * Résolveur à brancher sur le serveur de ressources OAuth2 des services
     * servlet ; la gateway, réactive, a le sien (ISM-155).
     *
     * @param frontend    vérificateur des jetons {@code iss=iadaf-frontend}
     * @param userService vérificateur des jetons {@code iss=iadaf-user-service}
     * @return le résolveur limité à ces deux émetteurs, comparés à l'identique
     */
    static AuthenticationManagerResolver<HttpServletRequest> resolver(
            JwtDecoder frontend, JwtDecoder userService) {
        Map<String, AuthenticationManager> managers = Map.of(
                InternalJwtDecoders.FRONTEND_ISSUER,
                new JwtAuthenticationProvider(frontend)::authenticate,
                InternalJwtDecoders.USER_SERVICE_ISSUER,
                new JwtAuthenticationProvider(userService)::authenticate);
        return new JwtIssuerAuthenticationManagerResolver(managers::get);
    }
}
