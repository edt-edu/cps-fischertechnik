package io.github.mbdo.factoryscada;

import io.github.mbdo.factoryscada.frontend.dto.MissionExtensionConfigurationDTO;
import io.github.mbdo.factoryscada.mission.extension.EmptyMissionExtensionConfig;
import io.github.mbdo.factoryscada.mqtt.RawMqttOutboundGateway;
import io.github.mbdo.factoryscada.service.FactoryScada;
import io.github.mbdo.factoryscada.service.MissionExtensionService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.SpringBootConfiguration;
import org.springframework.boot.autoconfigure.EnableAutoConfiguration;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.ComponentScan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Starts the core alone, as an application without mission extension would do.
 */
@SpringBootTest(args = {
        "--configuration.path=classpath:test-configuration.yml",
        "--missions.parallelized.configuration.path=classpath:test-missions-parallelized-configuration.yml"})
class CoreContextTests {

    @SpringBootConfiguration
    @EnableAutoConfiguration
    @ComponentScan("io.github.mbdo.factoryscada")
    static class CoreOnlyApplication {
    }

    @MockBean
    private RawMqttOutboundGateway rawMqttOutboundGateway; // no MQTT broker needed

    @Autowired
    private FactoryScada factoryScada;

    @Autowired
    private MissionExtensionService missionExtensionService;

    @Test
    void contextLoadsWithoutMissionExtension() {
        assertEquals(8, factoryScada.getFactoryScadaInstance().machines().size());
        assertInstanceOf(EmptyMissionExtensionConfig.class, factoryScada.getMissionExtensionConfig());

        MissionExtensionConfigurationDTO configuration = missionExtensionService.getConfiguration();
        assertTrue(configuration.globalMissions().isEmpty());
        assertTrue(configuration.machines().isEmpty());
    }
}
