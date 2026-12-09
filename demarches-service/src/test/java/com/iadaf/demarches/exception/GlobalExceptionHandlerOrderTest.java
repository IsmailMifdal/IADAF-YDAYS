package com.iadaf.demarches.exception;

import com.iadaf.security.ApiExceptionHandler;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * {@link GlobalExceptionHandler} passe avant {@code ApiExceptionHandler}, quel
 * que soit l'ordre d'enregistrement : sans son {@code @Order}, le 500 générique
 * du module répondrait à la place du statut métier.
 */
class GlobalExceptionHandlerOrderTest {

    /** Contrôleur minimal qui lève l'erreur métier. */
    @RestController
    static class FailingController {

        /** Simule un doublon concurrent. */
        @GetMapping("/duplicate")
        void duplicate() {
            throw new DataIntegrityViolationException("duplicate key");
        }
    }

    /** Le handler du module est enregistré en premier : seul {@code @Order} peut inverser l'ordre. */
    @Test
    void theServiceHandlerWinsOverTheModuleHandler() throws Exception {
        MockMvc mockMvc = MockMvcBuilders.standaloneSetup(new FailingController())
                .setControllerAdvice(new ApiExceptionHandler(), new GlobalExceptionHandler())
                .build();

        mockMvc.perform(get("/duplicate")).andExpect(status().isConflict());
    }
}
