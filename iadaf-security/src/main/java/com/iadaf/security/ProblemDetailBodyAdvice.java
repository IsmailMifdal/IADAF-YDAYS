package com.iadaf.security;

import org.springframework.core.MethodParameter;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.http.converter.HttpMessageConverter;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.ResponseBodyAdvice;

/**
 * Retire {@code instance} et {@code detail} des corps ProblemDetail (ADR-0003
 * R3, proposée dans la PR #204) : Spring MVC y met le chemin de la requête et
 * parfois la valeur reçue, qui peuvent porter un identifiant ou une donnée
 * personnelle. Le ProblemDetail est modifié sur place, pas copié.
 */
@ControllerAdvice
public class ProblemDetailBodyAdvice implements ResponseBodyAdvice<Object> {

    /**
     * S'applique à toutes les réponses ; seuls les corps ProblemDetail sont modifiés.
     *
     * @param returnType    type de retour du handler
     * @param converterType convertisseur choisi
     * @return toujours {@code true}
     */
    @Override
    public boolean supports(MethodParameter returnType, Class<? extends HttpMessageConverter<?>> converterType) {
        return true;
    }

    /**
     * Retire {@code instance} et {@code detail} d'un corps ProblemDetail.
     *
     * @param body                  corps à écrire
     * @param returnType            type de retour du handler
     * @param selectedContentType   type de contenu choisi
     * @param selectedConverterType convertisseur choisi
     * @param request               requête
     * @param response              réponse
     * @return le même corps, réduit s'il s'agit d'un ProblemDetail
     */
    @Override
    public Object beforeBodyWrite(Object body, MethodParameter returnType, MediaType selectedContentType,
            Class<? extends HttpMessageConverter<?>> selectedConverterType,
            ServerHttpRequest request, ServerHttpResponse response) {
        if (body instanceof ProblemDetail problem) {
            problem.setInstance(null);
            problem.setDetail(null);
        }
        return body;
    }
}
