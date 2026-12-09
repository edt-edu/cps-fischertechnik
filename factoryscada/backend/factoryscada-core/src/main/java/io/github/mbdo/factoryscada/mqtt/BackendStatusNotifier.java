package io.github.mbdo.factoryscada.mqtt;

import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.ContextClosedEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

/**
 * Publishes the backend status on the {@value #BACKEND_STATUS_TOPIC} MQTT topic:
 * "started" when the application is ready, "stopped" when it shuts down.
 */
@Component
public class BackendStatusNotifier {

    static final String BACKEND_STATUS_TOPIC = "internal/backendStatus";

    private final MqttPublisherService mqttPublisher;

    public BackendStatusNotifier(MqttPublisherService mqttPublisher) {
        this.mqttPublisher = mqttPublisher;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void onApplicationReady() {
        mqttPublisher.publish(BACKEND_STATUS_TOPIC, "started");
    }

    @EventListener(ContextClosedEvent.class)
    public void onShutdown() {
        mqttPublisher.publish(BACKEND_STATUS_TOPIC, "stopped");
    }
}
