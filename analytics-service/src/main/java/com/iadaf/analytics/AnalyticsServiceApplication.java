package com.iadaf.analytics;

import com.iadaf.security.IadafSecurityConfiguration;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.client.discovery.EnableDiscoveryClient;
import org.springframework.context.annotation.Import;

/** Anonymous counts of document pre-checks. */
@SpringBootApplication
@EnableDiscoveryClient
@Import(IadafSecurityConfiguration.class)
public class AnalyticsServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(AnalyticsServiceApplication.class, args);
    }
}
