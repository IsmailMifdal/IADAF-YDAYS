package com.iadaf.security;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ProblemDetail;
import org.springframework.http.converter.json.JacksonJsonHttpMessageConverter;
import org.springframework.http.server.ServletServerHttpRequest;
import org.springframework.http.server.ServletServerHttpResponse;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import java.net.URI;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Corps ProblemDetail sans {@code instance} ni {@code detail} (ADR-0003 R3) ;
 * les autres corps passent sans changement.
 */
class ProblemDetailBodyAdviceTest {

    /** Advice testé. */
    private final ProblemDetailBodyAdvice advice = new ProblemDetailBodyAdvice();

    /**
     * Passe le corps à l'advice comme le fait Spring MVC avant l'écriture.
     *
     * @param body corps de la réponse
     * @return le corps renvoyé par l'advice
     */
    private Object write(Object body) {
        return advice.beforeBodyWrite(body, null, MediaType.APPLICATION_PROBLEM_JSON,
                JacksonJsonHttpMessageConverter.class,
                new ServletServerHttpRequest(new MockHttpServletRequest("GET", "/demarches/42")),
                new ServletServerHttpResponse(new MockHttpServletResponse()));
    }

    /** Toutes les réponses passent par l'advice : le tri se fait sur le corps. */
    @Test
    void appliesToEveryResponse() {
        assertThat(advice.supports(null, JacksonJsonHttpMessageConverter.class)).isTrue();
    }

    @Test
    void removesTheInstanceAndTheDetail() {
        ProblemDetail problem = ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, "No user anna-42");
        problem.setInstance(URI.create("/demarches/42"));

        Object written = write(problem);

        assertThat(written).isSameAs(problem);
        assertThat(problem.getInstance()).isNull();
        assertThat(problem.getDetail()).isNull();
    }

    /** Le statut, le titre, le type et les propriétés restent : un code métier passe par une propriété. */
    @Test
    void keepsTheStatusTitleTypeAndProperties() {
        ProblemDetail problem = ProblemDetail.forStatus(HttpStatus.CONFLICT);
        problem.setType(URI.create("urn:iadaf:pack-folder-exists"));
        problem.setProperty("code", "PACK_FOLDER_EXISTS");

        write(problem);

        assertThat(problem.getStatus()).isEqualTo(409);
        assertThat(problem.getTitle()).isEqualTo("Conflict");
        assertThat(problem.getType()).isEqualTo(URI.create("urn:iadaf:pack-folder-exists"));
        assertThat(problem.getProperties()).containsEntry("code", "PACK_FOLDER_EXISTS");
    }

    @Test
    void leavesOtherBodiesUnchanged() {
        List<String> body = List.of("titre-sejour");

        assertThat(write(body)).isSameAs(body);
    }

    /** Réponse sans corps (204, par exemple). */
    @Test
    void acceptsAnEmptyBody() {
        assertThat(write(null)).isNull();
    }
}
