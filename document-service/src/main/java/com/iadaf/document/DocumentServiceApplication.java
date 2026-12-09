package com.iadaf.document;

import com.iadaf.security.IadafSecurityConfiguration;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * Service des pièces des dossiers. La vérification des jetons internes et le
 * format des erreurs viennent du module commun {@code iadaf-security}.
 */
@SpringBootApplication
@Import(IadafSecurityConfiguration.class)
// Purge quotidienne des pièces au-delà de la durée de conservation.
@EnableScheduling
public class DocumentServiceApplication {

    /**
     * Démarre le service.
     *
     * @param args arguments de la ligne de commande
     */
    public static void main(String[] args) {
        SpringApplication.run(DocumentServiceApplication.class, args);
    }
}
