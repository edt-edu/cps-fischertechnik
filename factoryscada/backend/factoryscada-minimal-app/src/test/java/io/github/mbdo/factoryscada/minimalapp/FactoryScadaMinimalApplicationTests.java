package io.github.mbdo.factoryscada.minimalapp;

import io.github.mbdo.factoryscada.mission.extension.EmptyMissionExtensionConfig;
import io.github.mbdo.factoryscada.mqtt.RawMqttOutboundGateway;
import io.github.mbdo.factoryscada.service.FactoryScada;
import io.github.mbdo.factoryscada.service.MissionExtensionService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

@SpringBootTest(args = "--configuration.path=classpath:test-configuration.yml")
class FactoryScadaMinimalApplicationTests {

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
        assertTrue(missionExtensionService.getConfiguration().globalMissions().isEmpty());
    }
}
