package io.github.mbdo.factoryscada.minimalapp;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * FactorySCADA backend with all the core features, without mission extension.
 */
@SpringBootApplication(scanBasePackages = "io.github.mbdo.factoryscada")
public class FactoryScadaMinimalApplication {

    public static void main(String[] args) {
        SpringApplication.run(FactoryScadaMinimalApplication.class, args);
    }
}
