package io.github.mbdo.factoryscada;

import io.github.mbdo.coretestapp.CoreTestApplication;
import io.github.mbdo.factoryscada.frontend.dto.MissionExtensionConfigurationDTO;
import io.github.mbdo.factoryscada.mission.extension.EmptyMissionExtensionConfig;
import io.github.mbdo.factoryscada.mqtt.MqttPublisherService;
import io.github.mbdo.factoryscada.mqtt.RawMqttOutboundGateway;
import io.github.mbdo.factoryscada.service.FactoryScada;
import io.github.mbdo.factoryscada.service.MissionExtensionService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.ApplicationContext;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Starts the core alone, as an application without mission extension would do.
 */
@SpringBootTest(classes = CoreTestApplication.class, args = {
        "--configuration.path=classpath:test-configuration.yml",
        "--missions.parallelized.configuration.path=classpath:test-missions-parallelized-configuration.yml"})
class CoreContextTests {

    // no MQTT broker needed; the MQTT gateway itself is not mocked, to check that the core registers it
    @MockBean
    private MqttPublisherService mqttPublisherService;

    @Autowired
    private ApplicationContext applicationContext;

    @Autowired
    private FactoryScada factoryScada;

    @Autowired
    private MissionExtensionService missionExtensionService;

    @Test
    void coreRegistersItsMqttGateway() {
        assertFalse(applicationContext.getBeansOfType(RawMqttOutboundGateway.class).isEmpty());
    }

    @Test
    void contextLoadsWithoutMissionExtension() {
        assertEquals(8, factoryScada.getFactoryScadaInstance().machines().size());
        assertInstanceOf(EmptyMissionExtensionConfig.class, factoryScada.getMissionExtensionConfig());

        MissionExtensionConfigurationDTO configuration = missionExtensionService.getConfiguration();
        assertTrue(configuration.globalMissions().isEmpty());
        assertTrue(configuration.machines().isEmpty());
    }
}
