package io.github.mbdo.coretestapp;

import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Application using the core alone, declared like a setup application: outside the core packages, which are
 * component-scanned explicitly.
 */
@SpringBootApplication(scanBasePackages = "io.github.mbdo.factoryscada")
public class CoreTestApplication {
}
