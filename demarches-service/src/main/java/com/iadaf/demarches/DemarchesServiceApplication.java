package com.iadaf.demarches;

import com.iadaf.security.IadafSecurityConfiguration;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.client.discovery.EnableDiscoveryClient;
import org.springframework.context.annotation.Import;

/**
 * Point d'entrée de demarches-service : suivi des démarches administratives de
 * l'utilisateur, derrière la sécurité commune du module {@code iadaf-security}.
 */
@SpringBootApplication
@EnableDiscoveryClient
@Import(IadafSecurityConfiguration.class)
public class DemarchesServiceApplication {

    /**
     * Démarre le service.
     *
     * @param args arguments de la ligne de commande
     */
    public static void main(String[] args) {
        SpringApplication.run(DemarchesServiceApplication.class, args);
    }
}
